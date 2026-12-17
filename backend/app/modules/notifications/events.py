import jdatetime
from sqlalchemy.orm import Session

from app.modules.bookings.models import Appointment
from app.modules.notifications.models import Notification, NotificationType
from app.modules.workshops.models import TimeSlot, Workshop
from app.core.config import settings
from app.modules.auth.models import User
from app.modules.notifications.models import SMSLog

def format_slot(slot: TimeSlot) -> str:
    date_text = jdatetime.date.fromgregorian(
        date=slot.slot_date,
    ).strftime("%Y/%m/%d")

    return (
        f"{date_text}، "
        f"ساعت {slot.start_time:%H:%M} تا {slot.end_time:%H:%M}"
    )


def add_appointment_notification(
    db: Session,
    appointment: Appointment,
    workshop: Workshop,
    slot: TimeSlot,
    notification_type: NotificationType,
    *,
    old_slot: TimeSlot | None = None,
) -> Notification:
    appointment_text = (
        f"نوبت شماره {appointment.id} "
        f"در تعمیرگاه «{workshop.name}»"
    )

    if notification_type == NotificationType.APPOINTMENT_BOOKED:
        title = "تأیید نوبت"
        body = (
            f"{appointment_text} برای {format_slot(slot)} "
            "ثبت و تأیید شد."
        )

    elif notification_type == NotificationType.APPOINTMENT_CANCELLED:
        title = "لغو نوبت"
        body = (
            f"{appointment_text} برای {format_slot(slot)} لغو شد."
        )
        if appointment.cancel_reason:
            body += f" دلیل لغو: {appointment.cancel_reason}"

    elif notification_type == NotificationType.APPOINTMENT_RESCHEDULED:
        if old_slot is None:
            raise ValueError("old_slot is required for rescheduling")

        title = "تغییر زمان نوبت"
        body = (
            f"زمان {appointment_text} "
            f"از {format_slot(old_slot)} "
            f"به {format_slot(slot)} تغییر کرد. "
            "نوبت شما تأییدشده است."
        )

    else:
        raise ValueError("Unsupported appointment notification type")

    notification = Notification(
        user_id=appointment.customer_id,
        appointment_id=appointment.id,
        type=notification_type,
        title=title,
        body=body,
    )
    db.add(notification)
    db.add(Notification(user_id=workshop.manager_id, appointment_id=appointment.id,
                        type=notification_type, title=title, body=body))

    if settings.SMS_ENABLED:
        db.flush()
        customer = db.get(User, appointment.customer_id)

        db.add(
            SMSLog(
                notification_id=notification.id,
                user_id=appointment.customer_id,
                phone=customer.phone,
                message=body,
            )
        )

    return notification

def system_message(db, user_id, title, body):
    db.add(Notification(user_id=user_id, type=NotificationType.SYSTEM, title=title, body=body))


def notify_admins(db, title, body):
    from sqlalchemy import select
    from app.modules.auth.models import UserRole
    for uid in db.scalars(select(User.id).where(User.role == UserRole.ADMIN, User.is_active.is_(True))):
        system_message(db, uid, title, body)
