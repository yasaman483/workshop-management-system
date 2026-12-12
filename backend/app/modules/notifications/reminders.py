from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import aliased

from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.auth.models import User
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.notifications.events import format_slot
from app.modules.notifications.models import (
    Notification,
    NotificationType,
    SMSLog,
)
from app.modules.workshops.models import TimeSlot, Workshop


EVENT_TYPES = (
    NotificationType.APPOINTMENT_BOOKED,
    NotificationType.APPOINTMENT_RESCHEDULED,
    NotificationType.APPOINTMENT_CANCELLED,
)


def enqueue_appointment_reminders(
    *,
    now: datetime | None = None,
) -> int:
    if not settings.SMS_ENABLED:
        return 0

    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    local_now = now.astimezone(ZoneInfo("Asia/Tehran"))
    horizon = local_now + timedelta(hours=24)

    event_notification = aliased(Notification)
    reminder_notification = aliased(Notification)

    latest_event_id = (
        select(func.coalesce(func.max(event_notification.id), 0))
        .where(
            event_notification.appointment_id == Appointment.id,
            event_notification.type.in_(EVENT_TYPES),
        )
        .correlate(Appointment)
        .scalar_subquery()
    )

    already_queued = exists(
        select(reminder_notification.id).where(
            reminder_notification.appointment_id == Appointment.id,
            reminder_notification.type
            == NotificationType.APPOINTMENT_REMINDER,
            reminder_notification.id > latest_event_id,
        )
    ).correlate(Appointment)

    statement = (
        select(Appointment)
        .join(TimeSlot, Appointment.slot_id == TimeSlot.id)
        .where(
            Appointment.status == AppointmentStatus.BOOKED,
            Appointment.reminder_sent_at.is_(None),
            ~already_queued,
            or_(
                TimeSlot.slot_date > local_now.date(),
                (
                    (TimeSlot.slot_date == local_now.date())
                    & (TimeSlot.start_time > local_now.time())
                ),
            ),
            or_(
                TimeSlot.slot_date < horizon.date(),
                (
                    (TimeSlot.slot_date == horizon.date())
                    & (TimeSlot.start_time <= horizon.time())
                ),
            ),
        )
        .order_by(
            TimeSlot.slot_date,
            TimeSlot.start_time,
            Appointment.id,
        )
        .limit(100)
        .with_for_update(of=Appointment, skip_locked=True)
        .execution_options(populate_existing=True)
    )

    queued_count = 0

    with SessionLocal() as db:
        try:
            appointments = list(db.scalars(statement).all())

            for appointment in appointments:
                # Recheck after obtaining the appointment lock.
                existing = db.scalar(
                    select(Appointment.id).where(
                        Appointment.id == appointment.id,
                        already_queued,
                    )
                )
                if existing is not None:
                    continue

                slot = db.get(TimeSlot, appointment.slot_id)
                workshop = db.get(Workshop, appointment.shop_id)
                customer = db.get(User, appointment.customer_id)

                body = (
                    f"یادآوری نوبت شماره {appointment.id} "
                    f"در تعمیرگاه «{workshop.name}»: "
                    f"{format_slot(slot)}. "
                    "نوبت شما تأییدشده است."
                )

                notification = Notification(
                    user_id=appointment.customer_id,
                    appointment_id=appointment.id,
                    type=NotificationType.APPOINTMENT_REMINDER,
                    title="یادآوری زمان مراجعه",
                    body=body,
                )
                db.add(notification)
                db.flush()

                db.add(
                    SMSLog(
                        notification_id=notification.id,
                        user_id=appointment.customer_id,
                        phone=customer.phone,
                        message=body,
                        next_attempt_at=now,
                    )
                )
                queued_count += 1

            db.commit()
        except Exception:
            db.rollback()
            raise

    return queued_count