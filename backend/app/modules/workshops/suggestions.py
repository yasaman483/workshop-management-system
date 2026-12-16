"""Workshop suggestion (R2): eligible workshops ranked by distance.

Eligibility (all required):
  * workshop is active and has valid coordinates          (R2.1)
  * it has >= 1 bookable slot in the requested window      (R2.2, R2.3)
    -- see availability.find_bookable_slots for the exact slot rules.

Ranking (no invented thresholds or scores):
  * with an origin: ascending straight-line distance, ties broken by the
    earliest bookable slot, then workshop id;
  * without an origin: earliest bookable slot, then workshop id, and
    distance_km is null.
Read-only: nothing is created, reserved or modified.
"""
from dataclasses import dataclass
from datetime import date, datetime, time

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.modules.workshops.availability import BookableSlot, find_bookable_slots
from app.modules.workshops.geo import haversine_km, is_valid_coordinate
from app.modules.workshops.models import Workshop, WorkshopSpecialty


@dataclass(frozen=True)
class Suggestion:
    workshop: Workshop
    distance_km: float | None
    slots: list[BookableSlot]  # every bookable slot in the window

    @property
    def first_slot_key(self):
        first = self.slots[0]
        return (first.slot_date, first.start_time)


def suggest_workshops(
    db: Session,
    *,
    origin: tuple[float, float] | None,
    from_date: date,
    to_date: date,
    city_ids: list[int] | None = None,
    specialty_ids: list[int] | None = None,
    max_distance_km: float | None = None,
    start_after: time | None = None,
    start_before: time | None = None,
    limit: int = 10,
    now: datetime | None = None,
) -> list[Suggestion]:
    if origin is not None and not is_valid_coordinate(*origin):
        raise ValueError("Invalid origin coordinates")

    stmt = (
        select(Workshop)
        .where(Workshop.is_active.is_(True))
        .options(joinedload(Workshop.manager), selectinload(Workshop.images),
                 selectinload(Workshop.specialty_links))
    )
    if city_ids:
        stmt = stmt.where(Workshop.city_id.in_(city_ids))
    if specialty_ids:
        stmt = stmt.where(
            Workshop.id.in_(
                select(WorkshopSpecialty.shop_id).where(
                    WorkshopSpecialty.specialty_id.in_(specialty_ids)
                )
            )
        )
    shops = [
        shop for shop in db.scalars(stmt).unique()
        if is_valid_coordinate(shop.latitude, shop.longitude)
    ]

    distances: dict[int, float | None] = {}
    for shop in shops:
        distances[shop.id] = (
            haversine_km(origin[0], origin[1], shop.latitude, shop.longitude)
            if origin is not None else None
        )
    if max_distance_km is not None and origin is not None:
        shops = [s for s in shops if distances[s.id] <= max_distance_km]

    slots_by_shop = find_bookable_slots(
        db,
        from_date=from_date,
        to_date=to_date,
        shop_ids=[s.id for s in shops],
        start_after=start_after,
        start_before=start_before,
        now=now,
    )
    suggestions = [
        Suggestion(shop, distances[shop.id], slots_by_shop[shop.id])
        for shop in shops
        if slots_by_shop.get(shop.id)
    ]
    if origin is not None:
        suggestions.sort(key=lambda s: (s.distance_km, s.first_slot_key, s.workshop.id))
    else:
        suggestions.sort(key=lambda s: (s.first_slot_key, s.workshop.id))
    return suggestions[:limit]
