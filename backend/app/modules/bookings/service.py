from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.notifications.events import add_appointment_notification
from app.modules.notifications.models import NotificationType
from app.modules.vehicles.models import Vehicle
from app.modules.workshops.models import SlotStatus, TimeSlot, Workshop

from .capacity import booked_count
from .timing import TEHRAN, change_deadline_passed, slot_start


class VehicleNotFoundError(Exception):
    pass


class SlotNotFoundError(Exception):
    pass


class SlotUnavailableError(Exception):
    pass


class WorkshopUnavailableError(Exception):
    pass


class SlotFullError(Exception):
    pass


class ActiveAppointmentExistsError(Exception):
    pass


class AppointmentNotFoundError(Exception):
    pass


class AppointmentNotCancellableError(Exception):
    pass


class AppointmentNotReschedulableError(Exception):
    pass


def _lock_customer_appointment(db: Session, customer_id: int, appointment_id: int) -> Appointment:
    # Serialize changes to this appointment before checking status or deadline.
    # Refresh any ORM-cached instance after waiting for a concurrent writer.
    appointment = db.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.customer_id == customer_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if appointment is None:
        raise AppointmentNotFoundError()

    return appointment


def _lock_slot(db: Session, slot_id: int) -> TimeSlot:
    slot = db.scalar(select(TimeSlot).where(TimeSlot.id == slot_id).with_for_update())

    if slot is None:
        raise SlotNotFoundError()

    return slot


def _has_active_booking(db: Session, vehicle_id: int) -> bool:
    active_appointment = db.scalar(
        select(Appointment.id)
        .where(
            Appointment.vehicle_id == vehicle_id,
            Appointment.status == AppointmentStatus.BOOKED,
        )
        .limit(1)
    )

    return active_appointment is not None


def _require_capacity(db: Session, slot: TimeSlot) -> None:
    """Check under the slot lock. The database guard remains authoritative."""
    if booked_count(db, slot.id) >= slot.capacity:
        raise SlotFullError()


def create_appointment(
    db: Session,
    customer_id: int,
    vehicle_id: int,
    slot_id: int,
    customer_note: str | None,
) -> Appointment:
    vehicle = db.scalar(
        select(Vehicle).where(
            Vehicle.id == vehicle_id,
            Vehicle.owner_id == customer_id,
            Vehicle.deleted_at.is_(None),
        )
    )

    if vehicle is None:
        raise VehicleNotFoundError()

    slot = _lock_slot(db, slot_id)
    workshop = db.get(Workshop, slot.shop_id)

    if workshop is None or not workshop.is_active:
        raise WorkshopUnavailableError()

    if slot.status != SlotStatus.OPEN:
        raise SlotUnavailableError()

    if slot_start(slot) <= datetime.now(TEHRAN):
        raise SlotUnavailableError()

    if _has_active_booking(db, vehicle_id):
        raise ActiveAppointmentExistsError()

    _require_capacity(db, slot)

    appointment = Appointment(
        customer_id=customer_id,
        vehicle_id=vehicle_id,
        shop_id=slot.shop_id,
        slot_id=slot.id,
        status=AppointmentStatus.BOOKED,
        customer_note=customer_note,
    )

    try:
        db.add(appointment)
        db.flush()
        add_appointment_notification(
            db=db,
            appointment=appointment,
            workshop=workshop,
            slot=slot,
            notification_type=NotificationType.APPOINTMENT_BOOKED,
        )
        db.commit()
        db.refresh(appointment)
    except DBAPIError as exc:
        db.rollback()

        # The slot can start between the Python check and the SQL trigger.
        if getattr(exc.orig, "sqlstate", None) == "CR003":
            raise SlotUnavailableError() from exc

        if not isinstance(exc, IntegrityError):
            raise

        if _has_active_booking(db, vehicle_id):
            raise ActiveAppointmentExistsError() from exc

        raise

    return appointment


def list_customer_appointments(
    db: Session,
    customer_id: int,
) -> list[Appointment]:
    return list(
        db.scalars(
            select(Appointment)
            .where(Appointment.customer_id == customer_id)
            .order_by(Appointment.created_at.desc(), Appointment.id.desc())
        ).all()
    )


def get_customer_appointment(
    db: Session,
    customer_id: int,
    appointment_id: int,
) -> Appointment | None:
    return db.scalar(
        select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.customer_id == customer_id,
        )
    )


def cancel_appointment(
    db: Session,
    customer_id: int,
    appointment_id: int,
    cancel_reason: str | None = None,
) -> Appointment:
    appointment = _lock_customer_appointment(db, customer_id, appointment_id)
    if appointment.status != AppointmentStatus.BOOKED:
        raise AppointmentNotCancellableError()

    slot = db.get(TimeSlot, appointment.slot_id)
    workshop = db.get(Workshop, appointment.shop_id)

    if slot is None or workshop is None:
        raise AppointmentNotCancellableError()

    if change_deadline_passed(slot, workshop.change_deadline_hours, datetime.now(TEHRAN)):
        raise AppointmentNotCancellableError()

    appointment.status = AppointmentStatus.CANCELLED
    appointment.cancelled_at = datetime.now(ZoneInfo("UTC"))
    appointment.cancelled_by = customer_id
    appointment.cancel_reason = cancel_reason
    appointment.status_changed_at = appointment.cancelled_at

    try:
        add_appointment_notification(
            db=db,
            appointment=appointment,
            workshop=workshop,
            slot=slot,
            notification_type=NotificationType.APPOINTMENT_CANCELLED,
        )
        db.commit()
        db.refresh(appointment)
    except IntegrityError:
        db.rollback()
        raise

    return appointment


def reschedule_appointment(
    db: Session,
    customer_id: int,
    appointment_id: int,
    new_slot_id: int,
) -> Appointment:
    appointment = _lock_customer_appointment(db, customer_id, appointment_id)
    if appointment.status != AppointmentStatus.BOOKED:
        raise AppointmentNotReschedulableError()

    old_slot = db.get(TimeSlot, appointment.slot_id)
    workshop = db.get(Workshop, appointment.shop_id)

    if old_slot is None or workshop is None:
        raise AppointmentNotReschedulableError()

    new_slot = _lock_slot(db, new_slot_id)
    if new_slot.shop_id != appointment.shop_id:
        raise SlotUnavailableError()

    if new_slot.id == old_slot.id:
        return appointment

    if not workshop.is_active:
        raise SlotUnavailableError()

    if new_slot.status != SlotStatus.OPEN:
        raise SlotUnavailableError()

    now = datetime.now(TEHRAN)
    if change_deadline_passed(old_slot, workshop.change_deadline_hours, now):
        raise AppointmentNotReschedulableError()
    if slot_start(new_slot) <= now:
        raise SlotUnavailableError()
    _require_capacity(db, new_slot)

    appointment.slot_id = new_slot.id
    appointment.reminder_sent_at = None

    try:
        add_appointment_notification(
            db=db,
            appointment=appointment,
            workshop=workshop,
            slot=new_slot,
            notification_type=NotificationType.APPOINTMENT_RESCHEDULED,
            old_slot=old_slot,
        )
        db.commit()
        db.refresh(appointment)
    except DBAPIError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "CR003":
            raise SlotUnavailableError() from exc
        raise

    return appointment
