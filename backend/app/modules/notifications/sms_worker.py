import logging
import random
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, update

from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.notifications.models import (
    Notification,
    NotificationType,
    SMSLog,
    SMSStatus,
)
from app.modules.notifications.smsir import SMSSendError, send_sms
from app.modules.workshops.models import TimeSlot

logger = logging.getLogger(__name__)

EVENT_TYPES = (
    NotificationType.APPOINTMENT_BOOKED,
    NotificationType.APPOINTMENT_RESCHEDULED,
    NotificationType.APPOINTMENT_CANCELLED,
)


def is_current_message(db, notification: Notification | None) -> bool:
    if notification is None:
        return False

    appointment = db.get(Appointment, notification.appointment_id)
    if appointment is None:
        return False

    latest_event_id = db.scalar(
        select(func.max(Notification.id)).where(
            Notification.appointment_id == appointment.id,
            Notification.user_id == notification.user_id,
            Notification.type.in_(EVENT_TYPES),
        )
    ) or 0

    if notification.type == NotificationType.APPOINTMENT_REMINDER:
        if appointment.status != AppointmentStatus.BOOKED:
            return False

        if notification.id <= latest_event_id:
            return False

        if appointment.reminder_sent_at is not None:
            return False

        slot = db.get(TimeSlot, appointment.slot_id)
        if slot is None:
            return False

        slot_start = datetime.combine(
            slot.slot_date,
            slot.start_time,
            tzinfo=ZoneInfo("Asia/Tehran"),
        )
        return slot_start > datetime.now(timezone.utc)

    if notification.type not in EVENT_TYPES:
        return False

    if notification.id != latest_event_id:
        return False

    if notification.type == NotificationType.APPOINTMENT_CANCELLED:
        return appointment.status == AppointmentStatus.CANCELLED

    return appointment.status == AppointmentStatus.BOOKED


def process_one_sms(sms_id: int) -> None:
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        # Persist an exclusive claim before making a network request.
        # FAILED + delivery_unknown prevents automatic resending if the
        # process stops after the provider may have accepted the request.
        result = db.execute(
            update(SMSLog)
            .where(
                SMSLog.id == sms_id,
                SMSLog.status == SMSStatus.PENDING,
                SMSLog.next_attempt_at <= now,
            )
            .values(
                status=SMSStatus.FAILED,
                last_error="delivery_unknown",
            )
            .execution_options(synchronize_session=False)
        )
        claimed = result.rowcount == 1
        db.commit()

        if not claimed:
            return

        sms = db.get(SMSLog, sms_id)
        notification = db.get(Notification, sms.notification_id)

        if not is_current_message(db, notification):
            sms.last_error = "superseded"
            db.commit()
            return

        if sms.attempt_count >= settings.SMS_MAX_ATTEMPTS:
            sms.last_error = "attempt_limit_reached"
            db.commit()
            return

        sms.attempt_count += 1
        db.commit()

        try:
            message_id = send_sms(sms.phone, sms.message)
        except SMSSendError as exc:
            sms.last_error = exc.code

            if (
                exc.retryable
                and sms.attempt_count < settings.SMS_MAX_ATTEMPTS
            ):
                delay = settings.SMS_RETRY_DELAY_SECONDS * (
                    2 ** (sms.attempt_count - 1)
                )
                delay += random.uniform(0, delay * 0.1)

                sms.status = SMSStatus.PENDING
                sms.next_attempt_at = datetime.now(timezone.utc) + timedelta(
                    seconds=delay
                )
        else:
            sms.status = SMSStatus.SENT
            sms.provider_message_id = message_id
            sms.sent_at = datetime.now(timezone.utc)
            sms.last_error = None

            if notification.type == NotificationType.APPOINTMENT_REMINDER:
                newer_event = (
                    select(Notification.id)
                    .where(
                        Notification.appointment_id == Appointment.id,
                        Notification.user_id == notification.user_id,
                        Notification.type.in_(EVENT_TYPES),
                        Notification.id > notification.id,
                    )
                    .correlate(Appointment)
                    .exists()
                )

                db.execute(
                    update(Appointment)
                    .where(
                        Appointment.id == notification.appointment_id,
                        Appointment.status == AppointmentStatus.BOOKED,
                        ~newer_event,
                    )
                    .values(reminder_sent_at=sms.sent_at)
                    .execution_options(synchronize_session=False)
                )

        db.commit()


def process_sms_queue(appointment_id: int | None = None) -> None:
    if not settings.SMS_ENABLED:
        return

    try:
        with SessionLocal() as db:
            statement = (
                select(SMSLog.id)
                .where(
                    SMSLog.status == SMSStatus.PENDING,
                    SMSLog.next_attempt_at <= datetime.now(timezone.utc),
                )
                .order_by(SMSLog.next_attempt_at, SMSLog.id)
                .limit(20)
            )

            if appointment_id is not None:
                statement = statement.join(
                    Notification,
                    Notification.id == SMSLog.notification_id,
                ).where(
                    Notification.appointment_id == appointment_id,
                )

            sms_ids = list(db.scalars(statement).all())
    except Exception:
        logger.error("Could not read the SMS queue")
        return

    for sms_id in sms_ids:
        try:
            process_one_sms(sms_id)
        except Exception:
            logger.error("SMS processing failed for log id %s", sms_id)
