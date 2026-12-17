from datetime import date, datetime, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select

from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.notifications.events import add_appointment_notification, format_slot
from app.modules.notifications.models import Notification, NotificationType
from .models import SlotStatus, TimeSlot, Workshop, WorkshopHoliday
from .router import DB, Owned

router = APIRouter(tags=["workshops"])


@router.get("/workshops/{workshop_id}/slots")
def slots(shop: Owned, db: DB, slot_date: date):
    return db.scalars(select(TimeSlot).where(TimeSlot.shop_id == shop.id,
        TimeSlot.slot_date == slot_date).order_by(TimeSlot.start_time)).all()


class SlotChange(BaseModel):
    status: SlotStatus | None = None
    capacity: int | None = Field(default=None, gt=0, le=32767)


@router.patch("/workshops/{workshop_id}/slots/{slot_id}")
def edit_slot(slot_id: int, data: SlotChange, shop: Owned, db: DB):
    slot = db.scalar(select(TimeSlot).where(TimeSlot.shop_id == shop.id,
        TimeSlot.id == slot_id).with_for_update())
    if not slot:
        raise HTTPException(404, "Slot not found")
    count = db.scalar(select(func.count()).select_from(Appointment).where(
        Appointment.slot_id == slot_id, Appointment.status == AppointmentStatus.BOOKED))
    if data.capacity is not None:
        if data.capacity < count:
            raise HTTPException(409, "Capacity below booking count")
        slot.capacity = data.capacity
    if data.status:
        if db.scalar(select(WorkshopHoliday.id).where(WorkshopHoliday.shop_id == shop.id,
                WorkshopHoliday.holiday_date == slot.slot_date)):
            raise HTTPException(409, "Holiday controls this slot")
        slot.status = data.status
        slot.blocked_reason = "MANUAL" if data.status == SlotStatus.BLOCKED else None
    db.commit()
    db.refresh(slot)
    return slot


class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ATTENDED", "CANCELLED", "NO_SHOW"]
    note: str | None = Field(default=None, max_length=1000)


@router.patch("/workshops/{workshop_id}/appointments/{appointment_id}")
def transition(appointment_id: int, data: Transition, shop: Owned, db: DB):
    item = db.scalar(select(Appointment).where(Appointment.shop_id == shop.id,
        Appointment.id == appointment_id).with_for_update())
    if not item:
        raise HTTPException(404, "Appointment not found")
    if item.status != AppointmentStatus.BOOKED:
        raise HTTPException(409, "Appointment already finalized")
    slot = db.get(TimeSlot, item.slot_id)
    now = datetime.now(timezone.utc)
    if data.status != "CANCELLED" and now < datetime.combine(
            slot.slot_date, slot.start_time, tzinfo=ZoneInfo("Asia/Tehran")):
        raise HTTPException(409, "Appointment has not started")
    item.status = AppointmentStatus(data.status)
    item.status_changed_at = now
    item.shop_note = data.note
    if data.status == "CANCELLED":
        item.cancelled_at = now
        item.cancelled_by = shop.manager_id
        item.cancel_reason = data.note
        add_appointment_notification(db, item, shop, slot, NotificationType.APPOINTMENT_CANCELLED)
    else:
        state = "مراجعه انجام شد" if data.status == "ATTENDED" else "عدم مراجعه"
        for uid in {item.customer_id, shop.manager_id}:
            db.add(Notification(user_id=uid, appointment_id=item.id,
                type=NotificationType.APPOINTMENT_STATUS_CHANGED, title=state,
                body=f"نوبت {item.id}، {shop.name}، {format_slot(slot)}، {state}"))
    db.commit()
    db.refresh(item)
    return item


@router.get("/workshops/{workshop_id}/working-hours")
def public_hours(workshop_id: int, db: DB):
    shop = db.get(Workshop, workshop_id)
    if not shop or not shop.is_active:
        raise HTTPException(404, "Workshop not found")
    return [{"weekday": day.weekday, "open_time": day.open_time, "close_time": day.close_time}
            for day in shop.working_days]
