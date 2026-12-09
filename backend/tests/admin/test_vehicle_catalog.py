from datetime import datetime, timezone

import pytest
from sqlalchemy import func, select

from app.modules.vehicles.models import (
    Vehicle,
    VehicleBrand,
    VehicleModel,
    VehicleType,
)


def _count(db_session, model):
    return db_session.scalar(select(func.count()).select_from(model))


def _post_brand(client, admin, auth_header, payload):
    return client.post(
        "/admin/vehicle-brands", json=payload, headers=auth_header(admin)
    )


def _delete_brand(client, admin, auth_header, brand_id):
    return client.delete(
        f"/admin/vehicle-brands/{brand_id}", headers=auth_header(admin)
    )


def _post_model(client, admin, auth_header, brand_id, payload):
    return client.post(
        f"/admin/vehicle-brands/{brand_id}/models",
        json=payload,
        headers=auth_header(admin),
    )


def _delete_model(client, admin, auth_header, model_id):
    return client.delete(
        f"/admin/vehicle-models/{model_id}", headers=auth_header(admin)
    )


# ---------- brands: create ----------

def test_create_brand(client, db_session, admin_user, auth_header):
    response = _post_brand(client, admin_user, auth_header, {"name": "پژو"})

    assert response.status_code == 201
    data = response.json()
    assert set(data) == {"id", "name"}
    assert data["name"] == "پژو"
    assert db_session.get(VehicleBrand, data["id"]).name == "پژو"


def test_create_brand_strips_name(client, admin_user, auth_header):
    data = _post_brand(client, admin_user, auth_header, {"name": "  پژو "}).json()
    assert data["name"] == "پژو"


def test_create_brand_accepts_max_length(client, admin_user, auth_header):
    response = _post_brand(client, admin_user, auth_header, {"name": "ا" * 60})
    assert response.status_code == 201


def test_create_duplicate_brand_returns_409(
    client, db_session, create_brand, admin_user, auth_header
):
    create_brand(name="پژو")

    response = _post_brand(client, admin_user, auth_header, {"name": "پژو"})

    assert response.status_code == 409
    assert _count(db_session, VehicleBrand) == 1


@pytest.mark.parametrize(
    "payload", [{}, {"name": ""}, {"name": "   "}, {"name": None}, {"name": "ا" * 61}]
)
def test_create_brand_invalid_name_returns_422(
    client, db_session, admin_user, auth_header, payload
):
    response = _post_brand(client, admin_user, auth_header, payload)

    assert response.status_code == 422
    assert _count(db_session, VehicleBrand) == 0


# ---------- brands: delete ----------

def test_delete_brand_without_models(
    client, db_session, create_brand, admin_user, auth_header
):
    brand_id = create_brand().id

    response = _delete_brand(client, admin_user, auth_header, brand_id)

    assert response.status_code == 204
    assert db_session.get(VehicleBrand, brand_id) is None


def test_delete_brand_twice_returns_404_the_second_time(
    client, create_brand, admin_user, auth_header
):
    brand_id = create_brand().id

    _delete_brand(client, admin_user, auth_header, brand_id)

    assert _delete_brand(client, admin_user, auth_header, brand_id).status_code == 404


def test_delete_missing_brand_returns_404(client, admin_user, auth_header):
    assert _delete_brand(client, admin_user, auth_header, 99999).status_code == 404


def test_delete_brand_that_has_models_returns_409(
    client, db_session, create_vehicle_model, admin_user, auth_header
):
    model = create_vehicle_model()

    response = _delete_brand(client, admin_user, auth_header, model.brand_id)

    assert response.status_code == 409
    assert _count(db_session, VehicleBrand) == 1
    assert _count(db_session, VehicleModel) == 1


# ---------- models: create ----------

def test_create_model(client, db_session, create_brand, admin_user, auth_header):
    brand = create_brand()

    response = _post_model(
        client,
        admin_user,
        auth_header,
        brand.id,
        {"name": "۲۰۶", "vehicle_type": "CAR"},
    )

    assert response.status_code == 201
    data = response.json()
    assert set(data) == {"id", "brand_id", "name", "vehicle_type"}
    assert data["brand_id"] == brand.id
    assert data["name"] == "۲۰۶"
    assert data["vehicle_type"] == "CAR"

    stored = db_session.get(VehicleModel, data["id"])
    assert stored.brand_id == brand.id
    assert stored.vehicle_type == VehicleType.CAR


@pytest.mark.parametrize("vehicle_type", [t.value for t in VehicleType])
def test_create_model_accepts_every_vehicle_type(
    client, create_brand, admin_user, auth_header, vehicle_type
):
    response = _post_model(
        client,
        admin_user,
        auth_header,
        create_brand().id,
        {"name": "مدل", "vehicle_type": vehicle_type},
    )

    assert response.status_code == 201
    assert response.json()["vehicle_type"] == vehicle_type


def test_create_model_strips_name(client, create_brand, admin_user, auth_header):
    data = _post_model(
        client,
        admin_user,
        auth_header,
        create_brand().id,
        {"name": "  ۲۰۶  ", "vehicle_type": "CAR"},
    ).json()
    assert data["name"] == "۲۰۶"


def test_same_model_name_is_allowed_in_different_brands(
    client, create_brand, admin_user, auth_header
):
    payload = {"name": "سمند", "vehicle_type": "CAR"}

    first = _post_model(client, admin_user, auth_header, create_brand().id, payload)
    second = _post_model(client, admin_user, auth_header, create_brand().id, payload)

    assert first.status_code == second.status_code == 201


def test_duplicate_model_name_in_same_brand_returns_409(
    client, db_session, create_brand, create_vehicle_model, admin_user, auth_header
):
    brand = create_brand()
    create_vehicle_model(brand=brand, name="۲۰۶")

    response = _post_model(
        client,
        admin_user,
        auth_header,
        brand.id,
        {"name": "۲۰۶", "vehicle_type": "SUV"},
    )

    assert response.status_code == 409
    assert _count(db_session, VehicleModel) == 1


def test_create_model_for_missing_brand_returns_404(
    client, db_session, admin_user, auth_header
):
    response = _post_model(
        client,
        admin_user,
        auth_header,
        99999,
        {"name": "۲۰۶", "vehicle_type": "CAR"},
    )

    assert response.status_code == 404
    assert _count(db_session, VehicleModel) == 0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"vehicle_type": "CAR"},
        {"name": "مدل"},
        {"name": "", "vehicle_type": "CAR"},
        {"name": "   ", "vehicle_type": "CAR"},
        {"name": None, "vehicle_type": "CAR"},
        {"name": "ا" * 81, "vehicle_type": "CAR"},
        {"name": "مدل", "vehicle_type": "BOGUS"},
        {"name": "مدل", "vehicle_type": None},
    ],
)
def test_create_model_invalid_payload_returns_422(
    client, db_session, create_brand, admin_user, auth_header, payload
):
    response = _post_model(client, admin_user, auth_header, create_brand().id, payload)

    assert response.status_code == 422
    assert _count(db_session, VehicleModel) == 0


# ---------- models: delete ----------

def test_delete_unused_model(
    client, db_session, create_vehicle_model, admin_user, auth_header
):
    model = create_vehicle_model()
    model_id, brand_id = model.id, model.brand_id

    response = _delete_model(client, admin_user, auth_header, model_id)

    assert response.status_code == 204
    assert db_session.get(VehicleModel, model_id) is None
    assert db_session.get(VehicleBrand, brand_id) is not None


def test_delete_model_twice_returns_404_the_second_time(
    client, create_vehicle_model, admin_user, auth_header
):
    model_id = create_vehicle_model().id

    _delete_model(client, admin_user, auth_header, model_id)

    assert _delete_model(client, admin_user, auth_header, model_id).status_code == 404


def test_delete_missing_model_returns_404(client, admin_user, auth_header):
    assert _delete_model(client, admin_user, auth_header, 99999).status_code == 404


def test_delete_model_used_by_a_vehicle_returns_409(
    client, db_session, create_vehicle, admin_user, auth_header
):
    vehicle = create_vehicle()

    response = _delete_model(client, admin_user, auth_header, vehicle.model_id)

    assert response.status_code == 409
    assert _count(db_session, VehicleModel) == 1
    assert _count(db_session, Vehicle) == 1


def test_delete_model_used_only_by_a_soft_deleted_vehicle_returns_409(
    client, db_session, create_vehicle, admin_user, auth_header
):
    vehicle = create_vehicle(deleted_at=datetime.now(timezone.utc))

    response = _delete_model(client, admin_user, auth_header, vehicle.model_id)

    assert response.status_code == 409
    assert _count(db_session, VehicleModel) == 1


# ---------- ids ----------

def test_non_integer_ids_return_422(client, admin_user, auth_header):
    assert _delete_brand(client, admin_user, auth_header, "abc").status_code == 422
    assert _delete_model(client, admin_user, auth_header, "abc").status_code == 422
    assert (
        _post_model(
            client, admin_user, auth_header, "abc", {"name": "x", "vehicle_type": "CAR"}
        ).status_code
        == 422
    )


# ---------- visible through the public catalog endpoints ----------

def test_created_brand_and_model_appear_in_public_catalog(
    client, admin_user, auth_header
):
    brand_id = _post_brand(client, admin_user, auth_header, {"name": "پژو"}).json()["id"]
    model_id = _post_model(
        client,
        admin_user,
        auth_header,
        brand_id,
        {"name": "۲۰۶", "vehicle_type": "CAR"},
    ).json()["id"]

    brands = client.get("/vehicle-brands", headers=auth_header(admin_user)).json()
    models = client.get(
        f"/vehicle-brands/{brand_id}/models", headers=auth_header(admin_user)
    ).json()

    assert any(item["id"] == brand_id for item in brands)
    assert any(item["id"] == model_id for item in models)