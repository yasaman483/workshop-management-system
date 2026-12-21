from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from app.modules.workshops.models import TimeSlot
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.modules.bookings import service
from app.modules.notifications import reminders, sms_worker
from app.modules.notifications.models import (
    Notification,
    NotificationType,
    SMSLog,
    SMSStatus,
)
from app.modules.notifications.smsir import SMSSendError


NOW = datetime(2030, 1, 1, 4, 30, tzinfo=timezone.utc)
TEHRAN = ZoneInfo("Asia/Tehran")


@pytest.fixture
def reminder_world(db_session, booking_context, monkeypatch):
    context = booking_context
    calls = []

    # Keep the booking confirmation out of the SMS queue in these tests.
    monkeypatch.setattr(settings, "SMS_ENABLED", False)

    start = (NOW + timedelta(hours=24)).astimezone(TEHRAN)
    slot = context["slot"]
    slot.slot_date = start.date()
    slot.start_time = start.time()
    slot.end_time = (start + timedelta(hours=4)).time()
    db_session.commit()

    appointment = service.create_appointment(
        db_session,
        context["customer"].id,
        context["vehicle"].id,
        slot.id,
        None,
    )

    monkeypatch.setattr(settings, "SMS_ENABLED", True)

    factory = sessionmaker(
        bind=db_session.get_bind(),
        expire_on_commit=False,
    )
    monkeypatch.setattr(reminders, "SessionLocal", factory)
    monkeypatch.setattr(sms_worker, "SessionLocal", factory)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return NOW.replace(tzinfo=None)
            return NOW.astimezone(tz)

    monkeypatch.setattr(sms_worker, "datetime", FrozenDateTime)

    def fake_send(phone, message):
        calls.append((phone, message))
        return "reminder-123"

    monkeypatch.setattr(sms_worker, "send_sms", fake_send)

    return context, appointment, calls


def reminder_logs(db):
    db.expire_all()
    return list(
        db.scalars(
            select(SMSLog)
            .join(Notification, SMSLog.notification_id == Notification.id)
            .where(
                Notification.type == NotificationType.APPOINTMENT_REMINDER
            )
            .order_by(SMSLog.id)
        ).all()
    )


def test_reminder_is_queued_once_and_marked_only_after_sending(
    db_session, reminder_world
):
    context, appointment, calls = reminder_world

    assert reminders.enqueue_appointment_reminders(now=NOW) == 1
    assert reminders.enqueue_appointment_reminders(now=NOW) == 0

    rows = reminder_logs(db_session)
    assert len(rows) == 1
    assert rows[0].phone == context["customer"].phone
    assert rows[0].status == SMSStatus.PENDING

    db_session.refresh(appointment)
    assert appointment.reminder_sent_at is None
    assert calls == []

    sms_worker.process_one_sms(rows[0].id)

    sms = reminder_logs(db_session)[0]
    db_session.refresh(appointment)
    assert sms.status == SMSStatus.SENT
    assert appointment.reminder_sent_at == sms.sent_at
    assert len(calls) == 1

    sms_worker.process_one_sms(sms.id)
    assert reminders.enqueue_appointment_reminders(now=NOW) == 0
    assert len(calls) == 1


@pytest.mark.parametrize(
    ("hours_from_now", "expected"),
    [
        (24, 1),
        (23, 1),
        (25, 0),
        (0, 0),
        (-1, 0),
    ],
)
def test_reminder_time_window(
    db_session, reminder_world, hours_from_now, expected
):
    context, _, _ = reminder_world
    start = (NOW + timedelta(hours=hours_from_now)).astimezone(TEHRAN)

    slot = context["slot"]
    slot.slot_date = start.date()
    slot.start_time = start.time()
    slot.end_time = (start + timedelta(hours=4)).time()
    db_session.commit()

    assert reminders.enqueue_appointment_reminders(now=NOW) == expected
    assert len(reminder_logs(db_session)) == expected


def test_cancelled_appointment_is_not_queued(
    db_session, reminder_world
):
    context, appointment, _ = reminder_world

    service.cancel_appointment(
        db_session,
        context["customer"].id,
        appointment.id,
    )

    assert reminders.enqueue_appointment_reminders(now=NOW) == 0
    assert reminder_logs(db_session) == []


def test_cancellation_after_queueing_prevents_reminder_send(
    db_session, reminder_world
):
    context, appointment, calls = reminder_world
    assert reminders.enqueue_appointment_reminders(now=NOW) == 1
    sms_id = reminder_logs(db_session)[0].id

    service.cancel_appointment(
        db_session,
        context["customer"].id,
        appointment.id,
    )

    sms_worker.process_one_sms(sms_id)

    sms = reminder_logs(db_session)[0]
    assert sms.status == SMSStatus.FAILED
    assert sms.last_error == "superseded"
    assert calls == []


def test_reschedule_replaces_old_reminder(
    db_session, reminder_world
):
    context, appointment, calls = reminder_world
    assert reminders.enqueue_appointment_reminders(now=NOW) == 1
    old_sms_id = reminder_logs(db_session)[0].id

    new_start = (NOW + timedelta(hours=20)).astimezone(TEHRAN)
    new_slot = TimeSlot(
        shop_id=context["workshop"].id,
        slot_date=new_start.date(),
        start_time=new_start.time(),
        end_time=(new_start + timedelta(hours=4)).time(),
        capacity=2,
    )
    db_session.add(new_slot)
    db_session.commit()

    service.reschedule_appointment(
        db_session,
        context["customer"].id,
        appointment.id,
        new_slot.id,
    )

    sms_worker.process_one_sms(old_sms_id)
    assert calls == []

    assert reminders.enqueue_appointment_reminders(now=NOW) == 1
    rows = reminder_logs(db_session)
    assert len(rows) == 2
    assert rows[0].last_error == "superseded"

    sms_worker.process_one_sms(rows[1].id)
    assert len(calls) == 1
    assert reminder_logs(db_session)[1].status == SMSStatus.SENT


def test_sent_marker_is_reset_on_reschedule(
    db_session, reminder_world
):
    context, appointment, _ = reminder_world
    assert reminders.enqueue_appointment_reminders(now=NOW) == 1

    sms_worker.process_one_sms(reminder_logs(db_session)[0].id)
    db_session.refresh(appointment)
    assert appointment.reminder_sent_at is not None

    new_start = (NOW + timedelta(hours=20)).astimezone(TEHRAN)
    new_slot = TimeSlot(
        shop_id=context["workshop"].id,
        slot_date=new_start.date(),
        start_time=new_start.time(),
        end_time=(new_start + timedelta(hours=4)).time(),
        capacity=2,
    )
    db_session.add(new_slot)
    db_session.commit()

    service.reschedule_appointment(
        db_session,
        context["customer"].id,
        appointment.id,
        new_slot.id,
    )

    db_session.refresh(appointment)
    assert appointment.reminder_sent_at is None
    assert reminders.enqueue_appointment_reminders(now=NOW) == 1


def test_failed_send_does_not_mark_reminder_as_sent(
    db_session, reminder_world, monkeypatch
):
    _, appointment, _ = reminder_world
    assert reminders.enqueue_appointment_reminders(now=NOW) == 1

    def fail(phone, message):
        raise SMSSendError("connection_unavailable", retryable=True)

    monkeypatch.setattr(sms_worker, "send_sms", fail)
    sms_worker.process_one_sms(reminder_logs(db_session)[0].id)

    sms = reminder_logs(db_session)[0]
    db_session.refresh(appointment)
    assert sms.status == SMSStatus.PENDING
    assert appointment.reminder_sent_at is None

    # Retry the existing log; do not generate another reminder.
    assert reminders.enqueue_appointment_reminders(now=NOW) == 0
    assert len(reminder_logs(db_session)) == 1


def test_disabled_sms_does_not_queue_reminders(
    db_session, reminder_world, monkeypatch
):
    monkeypatch.setattr(settings, "SMS_ENABLED", False)

    assert reminders.enqueue_appointment_reminders(now=NOW) == 0
    assert reminder_logs(db_session) == []