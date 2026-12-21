from datetime import date, time
from types import SimpleNamespace

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.exc import IntegrityError

from app.core.security import create_access_token
from app.modules.bookings import service
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.notifications.events import format_slot
from app.modules.notifications.models import Notification, NotificationType
from app.modules.workshops.models import SlotStatus


def auth_headers(user):
    token = create_access_token(user.id, user.role.value)
    return {"Authorization": f"Bearer {token}"}


def notifications(db):
    return list(
        db.scalars(
            select(Notification).order_by(Notification.id)
        ).all()
    )


def book(db, context):
    return service.create_appointment(
        db=db,
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        slot_id=context["slot"].id,
        customer_note=None,
    )


def test_slot_text_uses_jalali_date():
    slot = SimpleNamespace(
        slot_date=date(2026, 3, 21),
        start_time=time(8),
        end_time=time(12),
    )

    assert format_slot(slot) == "1405/01/01، ساعت 08:00 تا 12:00"


def test_booking_lifecycle_creates_customer_notifications(
    client, db_session, booking_context
):
    context = booking_context
    headers = auth_headers(context["customer"])

    response = client.post(
        "/appointments",
        headers=headers,
        json={
            "vehicle_id": context["vehicle"].id,
            "slot_id": context["slot"].id,
        },
    )
    assert response.status_code == 201
    appointment_id = response.json()["id"]

    rows = [n for n in notifications(db_session) if n.user_id == context["customer"].id]
    assert len(rows) == 1
    assert rows[0].type == NotificationType.APPOINTMENT_BOOKED
    assert rows[0].user_id == context["customer"].id
    assert rows[0].appointment_id == appointment_id
    assert rows[0].is_read is False
    assert context["workshop"].name in rows[0].body
    assert format_slot(context["slot"]) in rows[0].body

    new_slot = context["make_slot"]()
    response = client.post(
        f"/appointments/{appointment_id}/reschedule",
        headers=headers,
        json={"new_slot_id": new_slot.id},
    )
    assert response.status_code == 200

    rows = [n for n in notifications(db_session) if n.user_id == context["customer"].id]
    assert len(rows) == 2
    assert rows[1].type == NotificationType.APPOINTMENT_RESCHEDULED
    assert format_slot(context["slot"]) in rows[1].body
    assert format_slot(new_slot) in rows[1].body

    response = client.post(
        f"/appointments/{appointment_id}/cancel",
        headers=headers,
        json={"cancel_reason": "تغییر برنامه"},
    )
    assert response.status_code == 200

    rows = [n for n in notifications(db_session) if n.user_id == context["customer"].id]
    assert len(rows) == 3
    assert rows[2].type == NotificationType.APPOINTMENT_CANCELLED
    assert format_slot(new_slot) in rows[2].body
    assert "تغییر برنامه" in rows[2].body
    assert all(
        row.user_id == context["customer"].id
        and row.appointment_id == appointment_id
        for row in rows
    )

    response = client.get("/notifications", headers=headers)
    assert response.status_code == 200
    assert [item["type"] for item in response.json()["items"]] == [
        "APPOINTMENT_CANCELLED",
        "APPOINTMENT_RESCHEDULED",
        "APPOINTMENT_BOOKED",
    ]

    response = client.get("/notifications/unread-count", headers=headers)
    assert response.json() == {"unread_count": 3}

    # Cancelling an already-cancelled appointment must not add another notice.
    response = client.post(
        f"/appointments/{appointment_id}/cancel",
        headers=headers,
        json={},
    )
    assert response.status_code == 409
    assert len(notifications(db_session)) == 6


def test_same_slot_does_not_create_another_notification(
    db_session, booking_context
):
    context = booking_context
    appointment = book(db_session, context)

    service.reschedule_appointment(
        db=db_session,
        customer_id=context["customer"].id,
        appointment_id=appointment.id,
        new_slot_id=context["slot"].id,
    )

    assert len(notifications(db_session)) == 2


@pytest.mark.parametrize("operation", ["create", "cancel", "reschedule"])
def test_rejected_operation_does_not_add_notification(
    db_session, booking_context, create_user, operation
):
    context = booking_context

    if operation == "create":
        context["slot"].status = SlotStatus.BLOCKED
        db_session.commit()

        with pytest.raises(service.SlotUnavailableError):
            book(db_session, context)

        assert notifications(db_session) == []
        return

    appointment = book(db_session, context)

    if operation == "cancel":
        other = create_user(phone="09123334444")
        with pytest.raises(service.AppointmentNotFoundError):
            service.cancel_appointment(
                db_session, other.id, appointment.id,
            )

    else:
        blocked_slot = context["make_slot"](status=SlotStatus.BLOCKED)
        with pytest.raises(service.SlotUnavailableError):
            service.reschedule_appointment(
                db_session,
                context["customer"].id,
                appointment.id,
                blocked_slot.id,
            )

    assert len(notifications(db_session)) == 2
    db_session.refresh(appointment)
    assert appointment.status == AppointmentStatus.BOOKED
    assert appointment.slot_id == context["slot"].id


@pytest.mark.parametrize("operation", ["create", "cancel", "reschedule"])
def test_notification_failure_rolls_back_booking_change(
    db_session, booking_context, operation
):
    context = booking_context
    appointment = None

    if operation != "create":
        appointment = book(db_session, context)

    new_slot = context["make_slot"]()
    original_slot_id = context["slot"].id

    # Cause a real database failure when the new notification is flushed.
    def invalidate_notification(session, flush_context, instances):
        for obj in session.new:
            if isinstance(obj, Notification):
                obj.title = None

    event.listen(db_session, "before_flush", invalidate_notification)

    try:
        with pytest.raises(IntegrityError):
            if operation == "create":
                book(db_session, context)
            elif operation == "cancel":
                service.cancel_appointment(
                    db_session,
                    context["customer"].id,
                    appointment.id,
                )
            else:
                service.reschedule_appointment(
                    db_session,
                    context["customer"].id,
                    appointment.id,
                    new_slot.id,
                )
    finally:
        event.remove(db_session, "before_flush", invalidate_notification)

    if operation == "create":
        count = db_session.scalar(
            select(func.count(Appointment.id))
        )
        assert count == 0
        assert notifications(db_session) == []
    else:
        db_session.refresh(appointment)
        assert appointment.status == AppointmentStatus.BOOKED
        assert appointment.slot_id == original_slot_id
        assert appointment.cancelled_at is None
        assert len(notifications(db_session)) == 2