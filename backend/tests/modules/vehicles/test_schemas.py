import pytest
from pydantic import ValidationError

from app.modules.vehicles.schemas import VehicleUpdate


def test_vehicle_update_rejects_null_model_id():
    with pytest.raises(ValidationError):
        VehicleUpdate(model_id=None)


@pytest.mark.parametrize(
    "payload",
    [
        {"plate_left": None},
        {"plate_letter": None},
        {"plate_serial": None},
        {"plate_region": None},
    ],
)
def test_vehicle_update_rejects_null_plate_component(payload):
    with pytest.raises(ValidationError):
        VehicleUpdate(**payload)


def test_vehicle_update_accepts_model_only():
    update = VehicleUpdate(model_id=12)

    assert update.model_id == 12


def test_vehicle_update_accepts_complete_plate():
    update = VehicleUpdate(
        plate_left="34",
        plate_letter="ب",
        plate_serial="678",
        plate_region="90",
    )

    assert update.plate_left == "34"
    assert update.plate_letter == "ب"
    assert update.plate_serial == "678"
    assert update.plate_region == "90"
