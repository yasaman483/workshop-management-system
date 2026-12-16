from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.vehicles.models import Vehicle
from app.modules.workshops.models import Workshop, TimeSlot, SlotStatus
from app.modules.notifications.events import add_appointment_notification
from app.modules.notifications.models import NotificationType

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

    slot = db.scalar(
        select(TimeSlot)
        .where(TimeSlot.id == slot_id)
        .with_for_update()
    )

    if slot is None:
        raise SlotNotFoundError()

    workshop = db.get(Workshop, slot.shop_id)

    if workshop is None or not workshop.is_active:
        raise WorkshopUnavailableError()

    if slot.status != SlotStatus.OPEN:
        raise SlotUnavailableError()

    now_tehran = datetime.now(ZoneInfo("Asia/Tehran"))
    slot_start = datetime.combine(
        slot.slot_date,
        slot.start_time,
        tzinfo=ZoneInfo("Asia/Tehran"),
    )

    if slot_start <= now_tehran:
        raise SlotUnavailableError()

    active_appointment = db.scalar(
        select(Appointment.id).where(
            Appointment.vehicle_id == vehicle_id,
            Appointment.status == AppointmentStatus.BOOKED,
        ).limit(1)
    )

    if active_appointment is not None:
        raise ActiveAppointmentExistsError()

    booked_count = db.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.slot_id == slot_id,
            Appointment.status == AppointmentStatus.BOOKED,
        )
    )

    if booked_count >= slot.capacity:
        raise SlotFullError()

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

        active_appointment = db.scalar(
            select(Appointment.id).where(
                Appointment.vehicle_id == vehicle_id,
                Appointment.status == AppointmentStatus.BOOKED,
            ).limit(1)
        )

        if active_appointment is not None:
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
    # Share the rescheduling lock so cancellation uses the latest status and slot.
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

    if appointment.status != AppointmentStatus.BOOKED:
        raise AppointmentNotCancellableError()

    slot = db.get(TimeSlot, appointment.slot_id)
    workshop = db.get(Workshop, appointment.shop_id)

    if slot is None or workshop is None:
        raise AppointmentNotCancellableError()

    tehran = ZoneInfo("Asia/Tehran")
    now_tehran = datetime.now(tehran)
    slot_start = datetime.combine(
        slot.slot_date,
        slot.start_time,
        tzinfo=tehran,
    )

    deadline = timedelta(hours=workshop.change_deadline_hours)

    if slot_start - now_tehran < deadline:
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

    if appointment.status != AppointmentStatus.BOOKED:
        raise AppointmentNotReschedulableError()

    old_slot = db.get(TimeSlot, appointment.slot_id)
    workshop = db.get(Workshop, appointment.shop_id)

    if old_slot is None or workshop is None:
        raise AppointmentNotReschedulableError()

    new_slot = db.scalar(
        select(TimeSlot)
        .where(TimeSlot.id == new_slot_id)
        .with_for_update()
    )

    if new_slot is None:
        raise SlotNotFoundError()

    if new_slot.shop_id != appointment.shop_id:
        raise SlotUnavailableError()

    if new_slot.id == old_slot.id:
        return appointment

    if not workshop.is_active:
        raise SlotUnavailableError()

    if new_slot.status != SlotStatus.OPEN:
        raise SlotUnavailableError()

    tehran = ZoneInfo("Asia/Tehran")
    now_tehran = datetime.now(tehran)

    old_slot_start = datetime.combine(
        old_slot.slot_date,
        old_slot.start_time,
        tzinfo=tehran,
    )

    new_slot_start = datetime.combine(
        new_slot.slot_date,
        new_slot.start_time,
        tzinfo=tehran,
    )

    deadline = timedelta(hours=workshop.change_deadline_hours)

    if old_slot_start - now_tehran < deadline:
        raise AppointmentNotReschedulableError()

    if new_slot_start <= now_tehran:
        raise SlotUnavailableError()

    booked_count = db.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.slot_id == new_slot.id,
            Appointment.status == AppointmentStatus.BOOKED,
        )
    )

    if booked_count >= new_slot.capacity:
        raise SlotFullError()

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
