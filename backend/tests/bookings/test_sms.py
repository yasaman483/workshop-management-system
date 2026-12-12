from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import create_access_token
from app.modules.bookings import service
from app.modules.notifications import sms_worker
from app.modules.notifications.models import SMSLog, SMSStatus
from app.modules.notifications.smsir import SMSSendError


@pytest.fixture
def sms_world(monkeypatch, db_session, booking_context):
    calls = []

    monkeypatch.setattr(settings, "SMS_ENABLED", True)
    monkeypatch.setattr(settings, "SMS_MAX_ATTEMPTS", 3)
    monkeypatch.setattr(settings, "SMS_RETRY_DELAY_SECONDS", 60)

    factory = sessionmaker(
        bind=db_session.get_bind(),
        expire_on_commit=False,
    )
    monkeypatch.setattr(sms_worker, "SessionLocal", factory)

    def fake_send(phone, message):
        calls.append((phone, message))
        return "12345"

    monkeypatch.setattr(sms_worker, "send_sms", fake_send)

    return booking_context, calls


def book(db, context):
    return service.create_appointment(
        db,
        context["customer"].id,
        context["vehicle"].id,
        context["slot"].id,
        None,
    )


def logs(db):
    db.expire_all()
    return list(
        db.scalars(select(SMSLog).order_by(SMSLog.id)).all()
    )


def make_due(db, sms):
    sms.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()


def test_sms_is_saved_then_sent_once(db_session, sms_world):
    context, calls = sms_world
    appointment = book(db_session, context)

    sms = logs(db_session)[0]
    assert sms.phone == context["customer"].phone
    assert sms.status == SMSStatus.PENDING
    assert sms.attempt_count == 0
    assert calls == []

    sms_worker.process_sms_queue(appointment.id)
    sms = logs(db_session)[0]
    assert sms.status == SMSStatus.SENT
    assert sms.attempt_count == 1
    assert sms.provider_message_id == "12345"
    assert sms.sent_at is not None

    sms_worker.process_sms_queue(appointment.id)
    assert len(calls) == 1


def test_retry_stops_at_attempt_limit(
    db_session, sms_world, monkeypatch
):
    context, _ = sms_world
    appointment = book(db_session, context)

    def fail(phone, message):
        raise SMSSendError("connection_unavailable", retryable=True)

    monkeypatch.setattr(sms_worker, "send_sms", fail)

    for attempt in range(1, 4):
        sms = logs(db_session)[0]
        make_due(db_session, sms)
        sms_worker.process_sms_queue(appointment.id)

        sms = logs(db_session)[0]
        assert sms.attempt_count == attempt
        expected = SMSStatus.PENDING if attempt < 3 else SMSStatus.FAILED
        assert sms.status == expected

        if attempt < 3:
            assert sms.next_attempt_at > datetime.now(timezone.utc)

    sms_worker.process_sms_queue(appointment.id)
    assert logs(db_session)[0].attempt_count == 3


def test_unknown_result_is_not_automatically_retried(
    db_session, sms_world, monkeypatch
):
    context, _ = sms_world
    appointment = book(db_session, context)

    def fail(phone, message):
        raise SMSSendError("delivery_unknown")

    monkeypatch.setattr(sms_worker, "send_sms", fail)
    sms_worker.process_sms_queue(appointment.id)
    sms_worker.process_sms_queue(appointment.id)

    sms = logs(db_session)[0]
    assert sms.status == SMSStatus.FAILED
    assert sms.attempt_count == 1
    assert sms.last_error == "delivery_unknown"


def test_cancel_supersedes_unsent_booking_sms(db_session, sms_world):
    context, calls = sms_world
    appointment = book(db_session, context)

    service.cancel_appointment(
        db_session,
        context["customer"].id,
        appointment.id,
        "تغییر برنامه",
    )

    sms_worker.process_sms_queue(appointment.id)

    rows = logs(db_session)
    assert len(rows) == 2
    assert rows[0].status == SMSStatus.FAILED
    assert rows[0].last_error == "superseded"
    assert rows[0].attempt_count == 0
    assert rows[1].status == SMSStatus.SENT
    assert len(calls) == 1
    assert "لغو شد" in calls[0][1]


def test_background_send_failure_does_not_fail_booking(
    client, db_session, sms_world, monkeypatch
):
    context, _ = sms_world

    def fail(phone, message):
        raise SMSSendError("connection_unavailable", retryable=True)

    monkeypatch.setattr(sms_worker, "send_sms", fail)

    token = create_access_token(
        context["customer"].id,
        context["customer"].role.value,
    )

    response = client.post(
        "/appointments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "vehicle_id": context["vehicle"].id,
            "slot_id": context["slot"].id,
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "BOOKED"

    sms = logs(db_session)[0]
    assert sms.status == SMSStatus.PENDING
    assert sms.attempt_count == 1