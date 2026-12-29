from datetime import date, datetime, time, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.modules.notifications.events import notify_admins

from ..bookings.timing import TEHRAN
from . import images, queries, service, suggestions
from .dependencies import DB, Manager, Owned
from .models import City, Specialty, Workshop, WorkshopSpecialty, WorkshopWorkingDay
from .schemas import (
    AppointmentState,
    CityOut,
    ManagerAppointmentOut,
    Origin,
    PublicSlotAvailability,
    SpecialtyOut,
    SuggestedSlot,
    TimeSlotGenerationRequest,
    TimeSlotGenerationResult,
    WeeklyScheduleOut,
    WeeklyScheduleUpdate,
    WorkshopCreate,
    WorkshopHolidayCreate,
    WorkshopHolidayOut,
    WorkshopOut,
    WorkshopPatch,
    WorkshopSuggestion,
    WorkshopSuggestionResponse,
)

router = APIRouter(prefix='/workshops', tags=['workshops'])


def _validate_availability_range(from_date: date, to_date: date) -> None:
    if to_date < from_date:
        raise HTTPException(422, 'to_date must be on or after from_date')

    if (to_date - from_date).days > 30:
        raise HTTPException(422, 'The requested date range cannot exceed 31 days')


def _assign_specialties(db: DB, shop: Workshop, ids: list[int]) -> None:
    service.check_specialties(db, ids)
    target_ids = list(dict.fromkeys(ids))
    target_set = set(target_ids)
    kept = [link for link in shop.specialty_links if link.specialty_id in target_set]
    existing_ids = {link.specialty_id for link in kept}
    shop.specialty_links = kept + [
        WorkshopSpecialty(specialty_id=sid) for sid in target_ids if sid not in existing_ids
    ]


def _coordinates(payload: WorkshopCreate, city_name: str) -> tuple:
    if payload.latitude is not None and payload.longitude is not None:
        return payload.latitude, payload.longitude
    return service.resolve_coordinates(city_name, payload.address)


@router.post('', response_model=WorkshopOut, status_code=201)
def create_workshop(payload: WorkshopCreate, manager: Manager, db: DB):
    """Register a new workshop owned by the authenticated shop manager."""
    city = service.city_name(db, payload.city_id)
    latitude, longitude = _coordinates(payload, city)
    shop = Workshop(
        manager_id=manager.id,
        latitude=latitude,
        longitude=longitude,
        **payload.model_dump(exclude={'latitude', 'longitude', 'specialty_ids'}),
    )
    if payload.specialty_ids:
        _assign_specialties(db, shop, payload.specialty_ids)
    db.add(shop)
    db.flush()
    notify_admins(db, "ثبت تعمیرگاه", f"{shop.name} ({shop.id})")
    db.commit()
    return shop


@router.get('/cities', response_model=list[CityOut])
def list_cities(db: DB):
    """Return all available cities ordered by ID."""
    return db.scalars(select(City).order_by(City.id)).all()


@router.get('/specialties', response_model=list[SpecialtyOut])
def list_specialties(db: DB):
    """Return all active workshop specialties ordered by ID."""
    return db.scalars(
        select(Specialty).where(Specialty.is_active.is_(True)).order_by(Specialty.id)
    ).all()


@router.get('/mine', response_model=list[WorkshopOut])
def list_my_workshops(manager: Manager, db: DB):
    """Return all workshops managed by the authenticated shop manager."""
    stmt = queries.workshop_query().where(Workshop.manager_id == manager.id).order_by(Workshop.id)
    return db.scalars(stmt).all()


@router.get('', response_model=list[WorkshopOut])
def list_workshops(
    db: DB,
    q: str | None = Query(None, min_length=1, max_length=150),
    city_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    specialty_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    sort_by: Literal['id', 'name', 'city_id', 'city', 'specialty'] = Query('id'),
    sort_order: Literal['asc', 'desc'] = Query('asc'),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """List active workshops with optional name search, multi-city/specialty filters, sorting, and pagination."""
    return queries.search_workshops(
        db,
        q=q,
        city_ids=city_id,
        specialty_ids=specialty_id,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=offset,
        limit=limit,
    )


@router.get('/suggestions', response_model=WorkshopSuggestionResponse)
def suggest_workshops(
    db: DB,
    latitude: float | None = Query(None, ge=-90, le=90, allow_inf_nan=False),
    longitude: float | None = Query(None, ge=-180, le=180, allow_inf_nan=False),
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    start_after: time | None = Query(None),
    start_before: time | None = Query(None),
    city_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    specialty_id: list[Annotated[int, Field(ge=1)]] | None = Query(None),
    max_distance_km: float | None = Query(None, gt=0, le=20100, allow_inf_nan=False),
    max_slots: int = Query(5, ge=1, le=50),
    limit: int = Query(10, ge=1, le=50),
):
    """Suggest active workshops that can take a booking, nearest first (read-only).

    Send both latitude and longitude to rank by straight-line distance; without
    them workshops are ranked by earliest bookable slot and distance_km is null.
    The window defaults to today (Tehran) through the next 6 days and may span
    at most 31 days. Only open, not-yet-started slots inside working hours with
    remaining capacity are returned.
    """
    if (latitude is None) != (longitude is None):
        raise HTTPException(422, 'Send both latitude and longitude, or neither')
    if max_distance_km is not None and latitude is None:
        raise HTTPException(422, 'max_distance_km requires latitude and longitude')
    today = datetime.now(TEHRAN).date()
    start = from_date or today
    end = to_date or start + timedelta(days=6)
    _validate_availability_range(start, end)
    if start_after and start_before and start_before < start_after:
        raise HTTPException(422, 'start_before must be at or after start_after')

    origin = (latitude, longitude) if latitude is not None else None
    found = suggestions.suggest_workshops(
        db,
        origin=origin,
        from_date=start,
        to_date=end,
        city_ids=city_id,
        specialty_ids=specialty_id,
        max_distance_km=max_distance_km,
        start_after=start_after,
        start_before=start_before,
        limit=limit,
    )
    return WorkshopSuggestionResponse(
        origin=Origin(latitude=latitude, longitude=longitude) if origin else None,
        from_date=start,
        to_date=end,
        sorted_by='distance' if origin else 'earliest_availability',
        results=[
            WorkshopSuggestion(
                workshop=WorkshopOut.model_validate(item.workshop),
                distance_km=None if item.distance_km is None else round(item.distance_km, 2),
                available_slot_count=len(item.slots),
                available_slots=[
                    SuggestedSlot(
                        slot_id=slot.slot_id,
                        slot_date=slot.slot_date,
                        start_time=slot.start_time,
                        end_time=slot.end_time,
                        remaining_capacity=slot.remaining_capacity,
                    )
                    for slot in item.slots[:max_slots]
                ],
            )
            for item in found
        ],
    )


@router.get('/{workshop_id}', response_model=WorkshopOut)
def read_workshop(workshop_id: int, db: DB):
    """Return public details for a single workshop by ID."""
    shop = db.scalar(queries.workshop_query().where(Workshop.id == workshop_id))
    if shop is None:
        raise HTTPException(404, 'Workshop not found')
    return shop


@router.patch('/{workshop_id}', response_model=WorkshopOut)
def edit_workshop(payload: WorkshopPatch, shop: Owned, db: DB):
    """Partially update an owned workshop's details, specialties, or map location."""
    updates = payload.model_dump(exclude_unset=True)
    validated_city = service.city_name(db, updates['city_id']) if 'city_id' in updates else None
    location_changed = 'address' in updates or 'city_id' in updates
    if location_changed and 'latitude' not in updates:
        city = validated_city if validated_city is not None else service.city_name(db, shop.city_id)
        updates['latitude'], updates['longitude'] = service.resolve_coordinates(
            city, updates.get('address', shop.address)
        )
    if 'specialty_ids' in updates:
        _assign_specialties(db, shop, updates.pop('specialty_ids'))
    for field, value in updates.items():
        setattr(shop, field, value)
    db.commit()
    return shop


router.include_router(images.router)


@router.get('/{workshop_id}/schedule', response_model=WeeklyScheduleOut)
def read_schedule(shop: Owned, db: DB):
    """Return the recurring weekly schedule to the workshop's manager."""
    statement = (
        select(WorkshopWorkingDay)
        .where(WorkshopWorkingDay.shop_id == shop.id)
        .options(selectinload(WorkshopWorkingDay.slot_templates))
        .order_by(WorkshopWorkingDay.weekday)
    )
    days = db.scalars(statement).all()
    return {'days': days}


@router.put('/{workshop_id}/schedule', response_model=WeeklyScheduleOut)
def update_schedule(
    payload: WeeklyScheduleUpdate,
    shop: Owned,
    db: DB,
):
    """Replace the workshop's recurring weekly schedule."""
    days = service.replace_weekly_schedule(
        db=db,
        shop_id=shop.id,
        payload=payload,
    )
    return {'days': days}


@router.post('/{workshop_id}/slots/generate', response_model=TimeSlotGenerationResult)
def generate_slots(
    payload: TimeSlotGenerationRequest,
    shop: Owned,
    db: DB,
):
    """Generate calendar slots for the workshop within the requested date range."""
    created_count = service.generate_time_slots(
        db=db,
        shop_id=shop.id,
        payload=payload,
    )
    return TimeSlotGenerationResult(
        from_date=payload.from_date,
        to_date=payload.to_date,
        created_count=created_count,
    )


@router.post(
    '/{workshop_id}/holidays',
    response_model=WorkshopHolidayOut,
    status_code=201,
)
def create_holiday(
    payload: WorkshopHolidayCreate,
    shop: Owned,
    db: DB,
):
    """Close the date and cancel all active bookings, notifying affected customers."""
    return service.create_holiday(
        db=db,
        shop=shop,
        payload=payload,
    )


@router.get(
    '/{workshop_id}/holidays',
    response_model=list[WorkshopHolidayOut],
)
def read_holidays(shop: Owned, db: DB):
    """List the workshop's holidays for its manager."""
    return service.list_holidays(db=db, shop_id=shop.id)


@router.delete(
    '/{workshop_id}/holidays/{holiday_id}',
    status_code=204,
    response_class=Response,
)
def remove_holiday(
    holiday_id: int,
    shop: Owned,
    db: DB,
):
    """Delete a holiday and reopen its generated calendar slots."""
    service.delete_holiday(
        db=db,
        shop_id=shop.id,
        holiday_id=holiday_id,
    )
    return Response(status_code=204)


@router.get(
    '/{workshop_id}/availability',
    response_model=list[PublicSlotAvailability],
)
def read_public_availability(
    workshop_id: int,
    db: DB,
    from_date: date = Query(...),
    to_date: date = Query(...),
):
    """Return public open and full slots for a workshop within a date range."""
    _validate_availability_range(from_date, to_date)
    return service.list_public_slot_availability(
        db=db,
        shop_id=workshop_id,
        from_date=from_date,
        to_date=to_date,
    )


@router.get(
    '/{workshop_id}/appointments',
    response_model=list[ManagerAppointmentOut],
)
def read_workshop_appointments(
    shop: Owned,
    db: DB,
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    status: AppointmentState | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    """List the appointments booked at an owned workshop (manager only)."""
    if from_date and to_date and to_date < from_date:
        raise HTTPException(422, 'to_date must be on or after from_date')
    return service.list_workshop_appointments(
        db=db,
        shop_id=shop.id,
        from_date=from_date,
        to_date=to_date,
        status=status,
        offset=offset,
        limit=limit,
    )
