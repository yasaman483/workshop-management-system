from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.modules.bookings import service
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.workshops.models import SlotStatus


def _freeze_service_time(monkeypatch, instant):
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return instant.astimezone(tz) if tz else instant.replace(tzinfo=None)

    monkeypatch.setattr(service, "datetime", FrozenDateTime)


@pytest.mark.parametrize("operation", ["create", "reschedule"])
@pytest.mark.parametrize("offset_us", [-1, 0, 1])
def test_booking_start_boundary(booking_context, db_session, monkeypatch, operation, offset_us):
    context = booking_context
    target = context["slot"]
    if operation == "reschedule":
        source = context["make_slot"]()
        appointment = service.create_appointment(
            db_session, context["customer"].id, context["vehicle"].id, source.id, None,
        )
    start = datetime.combine(target.slot_date, target.start_time, ZoneInfo("Asia/Tehran"))
    _freeze_service_time(monkeypatch, start + timedelta(microseconds=offset_us))

    def book():
        if operation == "create":
            return service.create_appointment(
                db_session, context["customer"].id, context["vehicle"].id, target.id, None,
            )
        return service.reschedule_appointment(
            db_session, context["customer"].id, appointment.id, target.id,
        )

    if offset_us < 0:
        assert book().slot_id == target.id
    else:
        with pytest.raises(service.SlotUnavailableError):
            book()
        if operation == "reschedule":
            db_session.refresh(appointment)
            assert appointment.slot_id == source.id


@pytest.mark.parametrize("operation", ["cancel", "reschedule"])
@pytest.mark.parametrize("offset_us", [-1, 0, 1])
def test_change_deadline_boundary(booking_context, db_session, monkeypatch, operation, offset_us):
    context = booking_context
    appointment = service.create_appointment(
        db_session, context["customer"].id, context["vehicle"].id, context["slot"].id, None,
    )
    target = context["make_slot"]()
    start = datetime.combine(
        context["slot"].slot_date, context["slot"].start_time, ZoneInfo("Asia/Tehran"),
    )
    boundary = start - timedelta(hours=context["workshop"].change_deadline_hours)
    _freeze_service_time(monkeypatch, boundary + timedelta(microseconds=offset_us))

    def change():
        if operation == "cancel":
            return service.cancel_appointment(db_session, context["customer"].id, appointment.id)
        return service.reschedule_appointment(
            db_session, context["customer"].id, appointment.id, target.id,
        )

    if offset_us <= 0:
        result = change()
        if operation == "cancel":
            assert result.status == AppointmentStatus.CANCELLED
        else:
            assert result.slot_id == target.id
    else:
        expected = (
            service.AppointmentNotCancellableError if operation == "cancel"
            else service.AppointmentNotReschedulableError
        )
        with pytest.raises(expected):
            change()
        db_session.refresh(appointment)
        assert appointment.status == AppointmentStatus.BOOKED
        assert appointment.slot_id == context["slot"].id


def test_create_appointment_saves_booking(booking_context, db_session):
    context = booking_context

    appointment = service.create_appointment(
        db_session,
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        slot_id=context["slot"].id,
        customer_note="Initial inspection",
    )

    assert appointment.id is not None
    assert appointment.customer_id == context["customer"].id
    assert appointment.vehicle_id == context["vehicle"].id
    assert appointment.shop_id == context["workshop"].id
    assert appointment.slot_id == context["slot"].id
    assert appointment.status == AppointmentStatus.BOOKED
    assert appointment.customer_note == "Initial inspection"


def test_create_appointment_rejects_missing_vehicle(
    booking_context, db_session
):
    context = booking_context

    with pytest.raises(service.VehicleNotFoundError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            999999,
            context["slot"].id,
            None,
        )


def test_create_appointment_rejects_foreign_vehicle(
    booking_context, create_user, db_session
):
    from app.modules.vehicles.models import Vehicle

    context = booking_context
    another_customer = create_user(phone="09125555555")

    vehicle = Vehicle(
        owner_id=another_customer.id,
        model_id=context["vehicle"].model_id,
        plate_left="34",
        plate_letter="ب",
        plate_serial="222",
        plate_region="67",
    )
    db_session.add(vehicle)
    db_session.commit()

    with pytest.raises(service.VehicleNotFoundError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            vehicle.id,
            context["slot"].id,
            None,
        )


def test_create_appointment_rejects_soft_deleted_vehicle(
    booking_context, db_session
):
    from datetime import datetime, timezone

    context = booking_context
    context["vehicle"].deleted_at = datetime.now(timezone.utc)
    db_session.commit()

    with pytest.raises(service.VehicleNotFoundError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            context["vehicle"].id,
            context["slot"].id,
            None,
        )


def test_create_appointment_rejects_missing_slot(
    booking_context, db_session
):
    context = booking_context

    with pytest.raises(service.SlotNotFoundError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            context["vehicle"].id,
            999999,
            None,
        )


def test_create_appointment_rejects_blocked_slot(
    booking_context, db_session
):
    context = booking_context
    slot = context["make_slot"](status=SlotStatus.BLOCKED)

    with pytest.raises(service.SlotUnavailableError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            context["vehicle"].id,
            slot.id,
            None,
        )


def test_create_appointment_rejects_past_slot(
    booking_context, db_session
):
    context = booking_context
    slot = context["make_slot"](
        slot_date=date.today() - timedelta(days=2)
    )

    with pytest.raises(service.SlotUnavailableError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            context["vehicle"].id,
            slot.id,
            None,
        )


def test_create_appointment_rejects_inactive_workshop(
    booking_context, db_session
):
    context = booking_context
    context["workshop"].is_active = False
    context["workshop"].deactivated_at = datetime.now(ZoneInfo("UTC"))
    db_session.commit()

    with pytest.raises(service.WorkshopUnavailableError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            context["vehicle"].id,
            context["slot"].id,
            None,
        )


def test_create_appointment_rejects_full_slot(
    booking_context, db_session
):
    context = booking_context
    slot = context["make_slot"](capacity=1)

    existing = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=slot.id,
        status=AppointmentStatus.BOOKED,
    )
    db_session.add(existing)
    db_session.commit()

    second_vehicle = context["make_vehicle"]("346")

    with pytest.raises(service.SlotFullError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            second_vehicle.id,
            slot.id,
            None,
        )


def test_create_appointment_rejects_second_active_booking_for_vehicle(
    booking_context, db_session
):
    context = booking_context

    existing = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
        status=AppointmentStatus.BOOKED,
    )
    db_session.add(existing)
    db_session.commit()

    another_slot = context["make_slot"]()

    with pytest.raises(service.ActiveAppointmentExistsError):
        service.create_appointment(
            db_session,
            context["customer"].id,
            context["vehicle"].id,
            another_slot.id,
            None,
        )

def test_cancel_appointment_records_cancellation(
    booking_context, db_session
):
    from datetime import datetime, timezone

    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    cancelled = service.cancel_appointment(
        db=db_session,
        customer_id=context["customer"].id,
        appointment_id=appointment.id,
        cancel_reason="Changed my plans",
    )

    assert cancelled.status == AppointmentStatus.CANCELLED
    assert cancelled.cancelled_at is not None
    assert cancelled.cancelled_by == context["customer"].id
    assert cancelled.cancel_reason == "Changed my plans"
    assert isinstance(cancelled.cancelled_at, datetime)
    assert cancelled.cancelled_at.tzinfo is not None

def test_cancel_appointment_rejects_cancellation_after_deadline(
    booking_context, db_session, monkeypatch
):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    context = booking_context
    slot = context["slot"]

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=slot.id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    tehran = ZoneInfo("Asia/Tehran")
    slot_start = datetime.combine(
        slot.slot_date,
        slot.start_time,
        tzinfo=tehran,
    )
    fixed_now = slot_start - timedelta(hours=7)

    monkeypatch.setattr(
        service,
        "datetime",
        type(
            "FrozenDateTime",
            (datetime,),
            {"now": classmethod(lambda cls, tz=None: fixed_now)},
        ),
    )

    with pytest.raises(service.AppointmentNotCancellableError):
        service.cancel_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
        )

    db_session.refresh(appointment)
    assert appointment.status == AppointmentStatus.BOOKED
    assert appointment.cancelled_at is None

def test_cancel_appointment_allows_cancellation_before_deadline(
    booking_context, db_session, monkeypatch
):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    context = booking_context
    slot = context["slot"]

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=slot.id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    tehran = ZoneInfo("Asia/Tehran")
    slot_start = datetime.combine(
        slot.slot_date,
        slot.start_time,
        tzinfo=tehran,
    )
    fixed_now = slot_start - timedelta(hours=15)

    monkeypatch.setattr(
        service,
        "datetime",
        type(
            "FrozenDateTime",
            (datetime,),
            {"now": classmethod(lambda cls, tz=None: fixed_now)},
        ),
    )

    cancelled = service.cancel_appointment(
        db=db_session,
        customer_id=context["customer"].id,
        appointment_id=appointment.id,
        cancel_reason="Changed my plans",
    )

    assert cancelled.status == AppointmentStatus.CANCELLED
    assert cancelled.cancelled_by == context["customer"].id
    assert cancelled.cancel_reason == "Changed my plans"
    assert cancelled.cancelled_at is not None

def test_reschedule_appointment_moves_booking_to_new_slot(
    booking_context, db_session
):
    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    new_slot = context["make_slot"]()

    rescheduled = service.reschedule_appointment(
        db=db_session,
        customer_id=context["customer"].id,
        appointment_id=appointment.id,
        new_slot_id=new_slot.id,
    )

    assert rescheduled.id == appointment.id
    assert rescheduled.slot_id == new_slot.id
    assert rescheduled.shop_id == context["workshop"].id
    assert rescheduled.status == AppointmentStatus.BOOKED

def test_reschedule_appointment_rejects_change_after_deadline(
    booking_context, db_session, monkeypatch
):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    context = booking_context
    slot = context["slot"]

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=slot.id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    new_slot = context["make_slot"]()

    tehran = ZoneInfo("Asia/Tehran")
    slot_start = datetime.combine(
        slot.slot_date,
        slot.start_time,
        tzinfo=tehran,
    )
    fixed_now = slot_start - timedelta(hours=7)

    monkeypatch.setattr(
        service,
        "datetime",
        type(
            "FrozenDateTime",
            (datetime,),
            {"now": classmethod(lambda cls, tz=None: fixed_now)},
        ),
    )

    with pytest.raises(service.AppointmentNotReschedulableError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
            new_slot_id=new_slot.id,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == slot.id
    assert appointment.status == AppointmentStatus.BOOKED

def test_reschedule_appointment_rejects_foreign_customer(
    booking_context, create_user, db_session
):
    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    another_customer = create_user(phone="09129999999")
    new_slot = context["make_slot"]()

    with pytest.raises(service.AppointmentNotFoundError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=another_customer.id,
            appointment_id=appointment.id,
            new_slot_id=new_slot.id,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == context["slot"].id
    assert appointment.status == AppointmentStatus.BOOKED

def test_reschedule_appointment_rejects_cancelled_appointment(
    booking_context, db_session
):
    from datetime import datetime, timezone

    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
        status=AppointmentStatus.CANCELLED,
        cancelled_at=datetime.now(timezone.utc),
        cancelled_by=context["customer"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    new_slot = context["make_slot"]()

    with pytest.raises(service.AppointmentNotReschedulableError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
            new_slot_id=new_slot.id,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == context["slot"].id
    assert appointment.status == AppointmentStatus.CANCELLED

def test_reschedule_appointment_rejects_slot_from_another_workshop(
    booking_context, create_workshop, db_session
):
    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    another_workshop = create_workshop()
    foreign_slot = context["make_slot"](
        workshop_id=another_workshop.id
    )

    with pytest.raises(service.SlotUnavailableError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
            new_slot_id=foreign_slot.id,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == context["slot"].id
    assert appointment.shop_id == context["workshop"].id

def test_reschedule_appointment_rejects_blocked_slot(
    booking_context, db_session
):
    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    blocked_slot = context["make_slot"](
        status=SlotStatus.BLOCKED
    )

    with pytest.raises(service.SlotUnavailableError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
            new_slot_id=blocked_slot.id,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == context["slot"].id
    assert appointment.status == AppointmentStatus.BOOKED

def test_reschedule_appointment_rejects_full_slot(
    booking_context, db_session
):
    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    full_slot = context["make_slot"](capacity=1)

    other_vehicle = context["make_vehicle"]("901")
    occupying_appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=other_vehicle.id,
        shop_id=context["workshop"].id,
        slot_id=full_slot.id,
    )
    db_session.add(occupying_appointment)
    db_session.commit()

    with pytest.raises(service.SlotFullError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
            new_slot_id=full_slot.id,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == context["slot"].id
    assert appointment.status == AppointmentStatus.BOOKED

def test_reschedule_appointment_rejects_missing_slot(
    booking_context, db_session
):
    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()

    with pytest.raises(service.SlotNotFoundError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
            new_slot_id=999999,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == context["slot"].id


def test_reschedule_appointment_rejects_past_slot(
    booking_context, db_session
):
    context = booking_context

    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()

    past_slot = context["make_slot"](
        slot_date=date.today() - timedelta(days=1)
    )

    with pytest.raises(service.SlotUnavailableError):
        service.reschedule_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
            new_slot_id=past_slot.id,
        )

    db_session.refresh(appointment)
    assert appointment.slot_id == context["slot"].id
    assert appointment.status == AppointmentStatus.BOOKED


def test_cancel_appointment_rolls_back_when_commit_fails(
    booking_context, db_session, monkeypatch
):
    from sqlalchemy.exc import IntegrityError

    context = booking_context
    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    original_rollback = db_session.rollback
    rollback_called = False

    def failing_commit():
        raise IntegrityError("cancel", {}, Exception("database error"))

    def tracking_rollback():
        nonlocal rollback_called
        rollback_called = True
        original_rollback()

    monkeypatch.setattr(db_session, "commit", failing_commit)
    monkeypatch.setattr(db_session, "rollback", tracking_rollback)

    with pytest.raises(IntegrityError):
        service.cancel_appointment(
            db=db_session,
            customer_id=context["customer"].id,
            appointment_id=appointment.id,
        )

    assert rollback_called is True

    monkeypatch.undo()
    db_session.refresh(appointment)
    assert appointment.status == AppointmentStatus.BOOKED
    assert appointment.cancelled_at is None

def test_create_appointment_locks_slot_before_checking_capacity(
    booking_context, db_session, monkeypatch
):
    from app.modules.workshops.models import TimeSlot

    context = booking_context
    original_scalar = db_session.scalar
    slot_queries = []

    def tracking_scalar(statement, *args, **kwargs):
        if any(
            description.get("entity") is TimeSlot
            for description in getattr(statement, "column_descriptions", [])
        ):
            slot_queries.append(statement)

        return original_scalar(statement, *args, **kwargs)

    monkeypatch.setattr(db_session, "scalar", tracking_scalar)

    service.create_appointment(
        db_session,
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        slot_id=context["slot"].id,
        customer_note=None,
    )

    assert slot_queries
    assert slot_queries[0]._for_update_arg is not None
