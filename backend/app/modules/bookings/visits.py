"""Manager decisions for an owned workshop. Persist status and notifications together."""

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.notifications.events import (
    add_appointment_notification,
    notify_visit_outcome,
)
from app.modules.notifications.models import NotificationType
from app.modules.workshops.models import TimeSlot, Workshop

from .models import Appointment, AppointmentStatus
from .service import AppointmentNotFoundError
from .timing import slot_start


class VisitConflict(Exception):
    """The requested transition is incompatible with the current visit."""


def finalize_visit(
    db: Session,
    shop: Workshop,
    appointment_id: int,
    *,
    status: AppointmentStatus,
    note: str | None,
    clock: Callable[[], datetime],
) -> Appointment:
    # Read the clock after acquiring the row lock, including any lock wait.
    if status == AppointmentStatus.BOOKED:
        raise VisitConflict("Expected a final status")
    item = db.scalar(
        select(Appointment)
        .where(Appointment.shop_id == shop.id, Appointment.id == appointment_id)
        .with_for_update()
    )
    if not item:
        raise AppointmentNotFoundError()
    if item.status != AppointmentStatus.BOOKED:
        raise VisitConflict("Appointment already finalized")
    slot = db.get(TimeSlot, item.slot_id)
    now = clock()
    if status != AppointmentStatus.CANCELLED and now < slot_start(slot):
        raise VisitConflict("Appointment has not started")
    item.status = status
    item.status_changed_at = now
    item.shop_note = note
    if status == AppointmentStatus.CANCELLED:
        item.cancelled_at = now
        item.cancelled_by = shop.manager_id
        item.cancel_reason = note
        add_appointment_notification(db, item, shop, slot, NotificationType.APPOINTMENT_CANCELLED)
    else:
        notify_visit_outcome(db, item, shop, slot)
    db.commit()
    db.refresh(item)
    return item
