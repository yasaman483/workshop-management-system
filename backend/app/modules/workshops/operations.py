from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.modules.bookings.capacity import booked_count
from app.modules.bookings.models import AppointmentStatus
from app.modules.bookings.service import AppointmentNotFoundError
from app.modules.bookings.visits import VisitConflict, finalize_visit

from .dependencies import DB, Owned
from .models import SlotStatus, TimeSlot, Workshop, WorkshopHoliday

router = APIRouter(tags=["workshops"])


@router.get("/workshops/{workshop_id}/slots")
def slots(shop: Owned, db: DB, slot_date: date):
    return db.scalars(
        select(TimeSlot)
        .where(TimeSlot.shop_id == shop.id, TimeSlot.slot_date == slot_date)
        .order_by(TimeSlot.start_time)
    ).all()


class SlotChange(BaseModel):
    status: SlotStatus | None = None
    capacity: int | None = Field(default=None, gt=0, le=32767)


@router.patch("/workshops/{workshop_id}/slots/{slot_id}")
def edit_slot(slot_id: int, data: SlotChange, shop: Owned, db: DB):
    slot = db.scalar(
        select(TimeSlot)
        .where(TimeSlot.shop_id == shop.id, TimeSlot.id == slot_id)
        .with_for_update()
    )
    if not slot:
        raise HTTPException(404, "Slot not found")
    if data.capacity is not None:
        if data.capacity < booked_count(db, slot_id):
            raise HTTPException(409, "Capacity below booking count")
        slot.capacity = data.capacity
    if data.status:
        if db.scalar(
            select(WorkshopHoliday.id).where(
                WorkshopHoliday.shop_id == shop.id, WorkshopHoliday.holiday_date == slot.slot_date
            )
        ):
            raise HTTPException(409, "Holiday controls this slot")
        slot.status = data.status
        slot.blocked_reason = "MANUAL" if data.status == SlotStatus.BLOCKED else None
    db.commit()
    db.refresh(slot)
    return slot


def visit_clock() -> datetime:
    return datetime.now(timezone.utc)


class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ATTENDED", "CANCELLED", "NO_SHOW"]
    note: str | None = Field(default=None, max_length=1000)


@router.patch("/workshops/{workshop_id}/appointments/{appointment_id}")
def transition(appointment_id: int, data: Transition, shop: Owned, db: DB):
    try:
        return finalize_visit(
            db,
            shop,
            appointment_id,
            status=AppointmentStatus(data.status),
            note=data.note,
            clock=visit_clock,
        )
    except AppointmentNotFoundError as error:
        raise HTTPException(404, "Appointment not found") from error
    except VisitConflict as error:
        raise HTTPException(409, str(error)) from error


@router.get("/workshops/{workshop_id}/working-hours")
def public_hours(workshop_id: int, db: DB):
    shop = db.get(Workshop, workshop_id)
    if not shop or not shop.is_active:
        raise HTTPException(404, "Workshop not found")
    return [
        {"weekday": day.weekday, "open_time": day.open_time, "close_time": day.close_time}
        for day in shop.working_days
    ]
