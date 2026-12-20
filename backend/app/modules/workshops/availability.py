"""Bookable-slot calculation shared by workshop suggestions (R2.2, R2.3).

A slot is bookable only when ALL of the following hold:

* its workshop is active;
* the slot itself is OPEN (holiday/blocked slots are BLOCKED);
* its date is not a workshop holiday;
* it lies inside the workshop's working hours for that weekday;
* it has not started yet (Asia/Tehran, same rule as booking creation);
* remaining capacity > 0, where remaining = capacity - BOOKED appointments
  (the same definition as the ``v_slot_availability`` view; ATTENDED,
  CANCELLED and NO_SHOW appointments do not consume capacity).

This module only reads data. Booking itself still enforces capacity under a
row lock and a database trigger (see bookings.service / fn_guard_slot_capacity).
"""
from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.workshops.models import (
    SlotStatus,
    TimeSlot,
    Workshop,
    WorkshopHoliday,
    WorkshopWorkingDay,
)

TEHRAN = ZoneInfo("Asia/Tehran")


def iran_weekday(day: date) -> int:
    """0 = Saturday ... 6 = Friday, identical to the SQL function iran_weekday."""
    return (day.weekday() + 2) % 7


@dataclass(frozen=True)
class BookableSlot:
    slot_id: int
    shop_id: int
    slot_date: date
    start_time: time
    end_time: time
    capacity: int
    booked_count: int

    @property
    def remaining_capacity(self) -> int:
        return self.capacity - self.booked_count


def find_bookable_slots(
    db: Session,
    *,
    from_date: date,
    to_date: date,
    shop_ids: list[int] | None = None,
    start_after: time | None = None,
    start_before: time | None = None,
    now: datetime | None = None,
) -> dict[int, list[BookableSlot]]:
    """Return bookable slots per workshop id, ordered by date and start time."""
    if shop_ids is not None and not shop_ids:
        return {}
    now = (now or datetime.now(TEHRAN)).astimezone(TEHRAN)

    booked = (
        select(Appointment.slot_id.label("slot_id"), func.count(Appointment.id).label("booked"))
        .where(Appointment.status == AppointmentStatus.BOOKED)
        .group_by(Appointment.slot_id)
        .subquery()
    )
    stmt = (
        select(TimeSlot, func.coalesce(booked.c.booked, 0))
        .join(Workshop, Workshop.id == TimeSlot.shop_id)
        .outerjoin(booked, booked.c.slot_id == TimeSlot.id)
        .where(
            Workshop.is_active.is_(True),
            TimeSlot.status == SlotStatus.OPEN,
            TimeSlot.slot_date >= from_date,
            TimeSlot.slot_date <= to_date,
        )
        .order_by(TimeSlot.shop_id, TimeSlot.slot_date, TimeSlot.start_time)
    )
    if shop_ids is not None:
        stmt = stmt.where(TimeSlot.shop_id.in_(shop_ids))
    if start_after is not None:
        stmt = stmt.where(TimeSlot.start_time >= start_after)
    if start_before is not None:
        stmt = stmt.where(TimeSlot.start_time <= start_before)
    rows = db.execute(stmt).all()
    if not rows:
        return {}

    involved = {slot.shop_id for slot, _ in rows}
    holidays = {
        (h.shop_id, h.holiday_date)
        for h in db.scalars(
            select(WorkshopHoliday).where(
                WorkshopHoliday.shop_id.in_(involved),
                WorkshopHoliday.holiday_date >= from_date,
                WorkshopHoliday.holiday_date <= to_date,
            )
        )
    }
    hours = {
        (d.shop_id, d.weekday): (d.open_time, d.close_time)
        for d in db.scalars(
            select(WorkshopWorkingDay).where(WorkshopWorkingDay.shop_id.in_(involved))
        )
    }

    result: dict[int, list[BookableSlot]] = {}
    for slot, booked_count in rows:
        if (slot.shop_id, slot.slot_date) in holidays:
            continue
        window = hours.get((slot.shop_id, iran_weekday(slot.slot_date)))
        if window is None or slot.start_time < window[0] or slot.end_time > window[1]:
            continue
        if datetime.combine(slot.slot_date, slot.start_time, tzinfo=TEHRAN) <= now:
            continue
        if slot.capacity - booked_count <= 0:
            continue
        result.setdefault(slot.shop_id, []).append(
            BookableSlot(
                slot_id=slot.id,
                shop_id=slot.shop_id,
                slot_date=slot.slot_date,
                start_time=slot.start_time,
                end_time=slot.end_time,
                capacity=slot.capacity,
                booked_count=booked_count,
            )
        )
    return result
