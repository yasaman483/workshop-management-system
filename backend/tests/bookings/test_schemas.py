from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.modules.bookings.schemas import (
    AppointmentCancel,
    AppointmentCreate,
    AppointmentResponse,
    AppointmentReschedule,
)


def test_appointment_create_accepts_valid_payload():
    schema = AppointmentCreate(vehicle_id=1, slot_id=2)

    assert schema.vehicle_id == 1
    assert schema.slot_id == 2
    assert schema.customer_note is None


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"vehicle_id": 0, "slot_id": 1},
        {"vehicle_id": 1, "slot_id": 0},
        {"vehicle_id": -1, "slot_id": 1},
        {"vehicle_id": "invalid", "slot_id": 1},
    ],
)
def test_appointment_create_rejects_invalid_payload(payload):
    with pytest.raises(ValidationError):
        AppointmentCreate(**payload)


def test_appointment_cancel_accepts_reason_up_to_500_characters():
    schema = AppointmentCancel(cancel_reason="x" * 500)

    assert len(schema.cancel_reason) == 500


def test_appointment_cancel_rejects_reason_over_500_characters():
    with pytest.raises(ValidationError):
        AppointmentCancel(cancel_reason="x" * 501)


@pytest.mark.parametrize("slot_id", [0, -1])
def test_appointment_reschedule_rejects_non_positive_slot_id(slot_id):
    with pytest.raises(ValidationError):
        AppointmentReschedule(new_slot_id=slot_id)


def test_appointment_response_supports_orm_attributes():
    now = datetime.now(timezone.utc)
    appointment = SimpleNamespace(
        id=1,
        customer_id=2,
        vehicle_id=3,
        shop_id=4,
        slot_id=5,
        status="BOOKED",
        customer_note=None,
        shop_note=None,
        created_at=now,
        updated_at=now,
    )

    response = AppointmentResponse.model_validate(appointment)

    assert response.id == 1
    assert response.status == "BOOKED"
    assert response.created_at == now
