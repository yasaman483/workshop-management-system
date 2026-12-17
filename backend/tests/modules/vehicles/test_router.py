from datetime import datetime, timezone

import pytest

from app.core.security import create_access_token
from app.modules.auth.models import UserRole


def auth_headers(user):
    token = create_access_token(user.id, user.role.value)
    return {"Authorization": f"Bearer {token}"}


def vehicle_payload(model_id, **overrides):
    payload = {
        "model_id": model_id,
        "plate_left": "12",
        "plate_letter": "الف",
        "plate_serial": "345",
        "plate_region": "67",
    }
    payload.update(overrides)
    return payload


# Authentication and authorization

def test_list_vehicles_requires_authentication(client):
    response = client.get("/vehicles")
    assert response.status_code == 401


def test_create_vehicle_requires_authentication(client):
    response = client.post("/vehicles", json={})
    assert response.status_code == 401


def test_get_vehicle_requires_authentication(client):
    response = client.get("/vehicles/1")
    assert response.status_code == 401


def test_update_vehicle_requires_authentication(client):
    response = client.patch("/vehicles/1", json={})
    assert response.status_code == 401


def test_delete_vehicle_requires_authentication(client):
    response = client.delete("/vehicles/1")
    assert response.status_code == 401


@pytest.mark.parametrize(
    "role",
    [UserRole.SHOP_MANAGER, UserRole.ADMIN],
)
def test_non_customer_cannot_access_vehicles(
    client, create_user, role
):
    user = create_user(role=role)

    response = client.get(
        "/vehicles",
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_non_customer_cannot_register_vehicle(
    client, create_user, create_vehicle_model
):
    user = create_user(role=UserRole.SHOP_MANAGER)
    model = create_vehicle_model()

    response = client.post(
        "/vehicles",
        json=vehicle_payload(model.id),
        headers=auth_headers(user),
    )

    assert response.status_code == 403


# Vehicle registration

def test_create_vehicle_success(
    client, create_user, create_vehicle_model
):
    user = create_user()
    model = create_vehicle_model()

    response = client.post(
        "/vehicles",
        json=vehicle_payload(model.id),
        headers=auth_headers(user),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["model_id"] == model.id
    assert data["plate_number"] == "12الف345-67"


def test_create_vehicle_uses_authenticated_user_as_owner(
    client, db_session, create_user, create_vehicle_model
):
    from app.modules.vehicles.models import Vehicle

    owner = create_user()
    model = create_vehicle_model()

    response = client.post(
        "/vehicles",
        json=vehicle_payload(model.id),
        headers=auth_headers(owner),
    )

    assert response.status_code == 201

    vehicle = db_session.get(Vehicle, response.json()["id"])

    assert vehicle.owner_id == owner.id


def test_create_vehicle_rejects_missing_fields(
    client, create_user
):
    user = create_user()

    response = client.post(
        "/vehicles",
        json={},
        headers=auth_headers(user),
    )

    assert response.status_code == 422


def test_create_vehicle_rejects_invalid_plate(
    client, create_user, create_vehicle_model
):
    user = create_user()
    model = create_vehicle_model()

    response = client.post(
        "/vehicles",
        json=vehicle_payload(
            model.id,
            plate_left="1",
        ),
        headers=auth_headers(user),
    )

    assert response.status_code == 422


def test_create_vehicle_rejects_invalid_plate_letter(
    client, create_user, create_vehicle_model
):
    user = create_user()
    model = create_vehicle_model()

    response = client.post(
        "/vehicles",
        json=vehicle_payload(
            model.id,
            plate_letter="ا",
        ),
        headers=auth_headers(user),
    )

    assert response.status_code == 422


def test_create_vehicle_rejects_nonexistent_model(
    client, create_user
):
    user = create_user()

    response = client.post(
        "/vehicles",
        json=vehicle_payload(999999),
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_create_vehicle_rejects_duplicate_active_plate(
    client, create_user, create_vehicle, create_vehicle_model
):
    user = create_user()
    another_user = create_user(phone="09121234568")
    model = create_vehicle_model()

    create_vehicle(
        owner=another_user,
        model=model,
    )

    response = client.post(
        "/vehicles",
        json=vehicle_payload(model.id),
        headers=auth_headers(user),
    )

    assert response.status_code == 409


# Vehicle listing

def test_customer_can_list_vehicles(
    client, create_user
):
    user = create_user()

    response = client.get(
        "/vehicles",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_vehicles_returns_only_current_users_vehicles(
    client, create_user, create_vehicle
):
    user = create_user()
    another_user = create_user(phone="09121234568")

    own_vehicle = create_vehicle(owner=user)

    create_vehicle(
        owner=another_user,
        plate_serial="346",
    )

    response = client.get(
        "/vehicles",
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    vehicles = response.json()

    assert len(vehicles) == 1
    assert vehicles[0]["id"] == own_vehicle.id


def test_list_vehicles_excludes_soft_deleted_vehicles(
    client, create_user, create_vehicle
):
    user = create_user()

    create_vehicle(
        owner=user,
        deleted_at=datetime.now(timezone.utc),
    )

    response = client.get(
        "/vehicles",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json() == []


# Vehicle details

def test_get_vehicle_details(
    client, create_user, create_vehicle
):
    user = create_user()
    vehicle = create_vehicle(owner=user)

    response = client.get(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == vehicle.id
    assert data["plate_number"] == "12الف345-67"


def test_get_nonexistent_vehicle_returns_404(
    client, create_user
):
    user = create_user()

    response = client.get(
        "/vehicles/999999",
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_customer_cannot_view_another_users_vehicle(
    client, create_user, create_vehicle
):
    user = create_user()
    another_user = create_user(phone="09121234568")
    vehicle = create_vehicle(owner=another_user)

    response = client.get(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_get_soft_deleted_vehicle_returns_404(
    client, create_user, create_vehicle
):
    user = create_user()

    vehicle = create_vehicle(
        owner=user,
        deleted_at=datetime.now(timezone.utc),
    )

    response = client.get(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 404



# Vehicle update

def test_update_vehicle_model_and_plate(
    client, create_user, create_vehicle,
    create_vehicle_model
):
    user = create_user()
    vehicle = create_vehicle(owner=user)

    new_model = create_vehicle_model(name="سمند")

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={
            "model_id": new_model.id,
            "plate_left": "34",
            "plate_letter": "ب",
            "plate_serial": "678",
            "plate_region": "90",
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["model_id"] == new_model.id
    assert data["plate_number"] == "34ب678-90"


def test_update_vehicle_can_change_only_model(
    client, create_user, create_vehicle,
    create_vehicle_model
):
    user = create_user()
    vehicle = create_vehicle(owner=user)

    new_model = create_vehicle_model(name="دنا")

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={"model_id": new_model.id},
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["model_id"] == new_model.id
    assert response.json()["plate_number"] == "12الف345-67"


def test_update_vehicle_rejects_duplicate_active_plate(
    client, create_user, create_vehicle,
    create_vehicle_model
):
    user = create_user()
    another_user = create_user(phone="09121234568")
    model = create_vehicle_model()

    vehicle = create_vehicle(
        owner=user,
        model=model,
        plate_serial="111",
    )

    create_vehicle(
        owner=another_user,
        model=model,
        plate_serial="222",
    )

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={
            "plate_left": "12",
            "plate_letter": "الف",
            "plate_serial": "222",
            "plate_region": "67",
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 409


def test_update_nonexistent_vehicle_returns_404(
    client, create_user
):
    user = create_user()

    response = client.patch(
        "/vehicles/999999",
        json={"plate_left": "34"},
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_customer_cannot_update_another_users_vehicle(
    client, create_user, create_vehicle
):
    user = create_user()
    another_user = create_user(phone="09121234568")
    vehicle = create_vehicle(owner=another_user)

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={"plate_left": "34"},
        headers=auth_headers(user),
    )

    assert response.status_code == 404

def test_update_vehicle_can_change_only_one_plate_component(
    client, create_user, create_vehicle
):
    user = create_user()
    vehicle = create_vehicle(owner=user)

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={"plate_serial": "678"},
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["plate_left"] == "12"
    assert response.json()["plate_letter"] == "الف"
    assert response.json()["plate_serial"] == "678"
    assert response.json()["plate_region"] == "67"
    assert response.json()["plate_number"] == "12الف678-67"


# Vehicle deletion

def test_delete_vehicle_soft_deletes_it(
    client, db_session, create_user, create_vehicle
):
    from app.modules.vehicles.models import Vehicle

    user = create_user()
    vehicle = create_vehicle(owner=user)

    response = client.delete(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 204

    db_session.refresh(vehicle)

    assert vehicle.deleted_at is not None


def test_deleted_vehicle_is_not_in_list(
    client, create_user, create_vehicle
):
    user = create_user()
    vehicle = create_vehicle(owner=user)

    delete_response = client.delete(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert delete_response.status_code == 204

    response = client.get(
        "/vehicles",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_customer_cannot_delete_another_users_vehicle(
    client, create_user, create_vehicle
):
    user = create_user()
    another_user = create_user(phone="09121234568")
    vehicle = create_vehicle(owner=another_user)

    response = client.delete(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_deleted_vehicle_plate_can_be_reused(
    client, create_user, create_vehicle,
    create_vehicle_model
):
    user = create_user()
    model = create_vehicle_model()

    vehicle = create_vehicle(
        owner=user,
        model=model,
    )

    delete_response = client.delete(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert delete_response.status_code == 204

    response = client.post(
        "/vehicles",
        json=vehicle_payload(model.id),
        headers=auth_headers(user),
    )

    assert response.status_code == 201


# Vehicle brands and models

def test_list_vehicle_brands_requires_authentication(client):
    response = client.get("/vehicle-brands")
    assert response.status_code == 401


def test_customer_can_list_vehicle_brands(
    client, create_user, create_brand
):
    user = create_user()
    brand = create_brand()

    response = client.get(
        "/vehicle-brands",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert any(
        item["id"] == brand.id
        for item in response.json()
    )


def test_list_vehicle_models_requires_authentication(client):
    response = client.get("/vehicle-brands/1/models")
    assert response.status_code == 401


def test_customer_can_list_models_of_a_brand(
    client, create_user, create_brand, create_vehicle_model
):
    user = create_user()
    brand = create_brand()
    model = create_vehicle_model(brand=brand)

    response = client.get(
        f"/vehicle-brands/{brand.id}/models",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert any(
        item["id"] == model.id
        for item in response.json()
    )


def test_list_models_of_nonexistent_brand_returns_404(
    client, create_user
):
    user = create_user()

    response = client.get(
        "/vehicle-brands/999999/models",
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_update_vehicle_rejects_empty_payload(
    client, create_user, create_vehicle
):
    user = create_user()
    vehicle = create_vehicle(owner=user)

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={},
        headers=auth_headers(user),
    )

    assert response.status_code == 422


def test_update_vehicle_rejects_nonexistent_model(
    client, create_user, create_vehicle
):
    user = create_user()
    vehicle = create_vehicle(owner=user)

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={"model_id": 999999},
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_update_soft_deleted_vehicle_returns_404(
    client, create_user, create_vehicle
):
    user = create_user()
    vehicle = create_vehicle(
        owner=user,
        deleted_at=datetime.now(timezone.utc),
    )

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={"plate_serial": "678"},
        headers=auth_headers(user),
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "role",
    [UserRole.SHOP_MANAGER, UserRole.ADMIN],
)
def test_non_customer_can_list_vehicle_catalog(
    client, create_user, create_brand, create_vehicle_model, role
):
    user = create_user(role=role)
    brand = create_brand()
    model = create_vehicle_model(brand=brand)

    brands_response = client.get(
        "/vehicle-brands",
        headers=auth_headers(user),
    )
    models_response = client.get(
        f"/vehicle-brands/{brand.id}/models",
        headers=auth_headers(user),
    )

    assert brands_response.status_code == 200
    assert models_response.status_code == 200
    assert any(item["id"] == brand.id for item in brands_response.json())
    assert any(item["id"] == model.id for item in models_response.json())

@pytest.mark.parametrize(
    "role",
    [UserRole.SHOP_MANAGER, UserRole.ADMIN],
)
def test_non_customer_cannot_view_vehicle_details(
    client, create_user, create_vehicle, role
):
    user = create_user(role=role)
    owner = create_user(phone="09121234568")
    vehicle = create_vehicle(owner=owner)

    response = client.get(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "role",
    [UserRole.SHOP_MANAGER, UserRole.ADMIN],
)
def test_non_customer_cannot_update_vehicle(
    client, create_user, create_vehicle, role
):
    user = create_user(role=role)
    owner = create_user(phone="09121234568")
    vehicle = create_vehicle(owner=owner)

    response = client.patch(
        f"/vehicles/{vehicle.id}",
        json={"plate_serial": "678"},
        headers=auth_headers(user),
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "role",
    [UserRole.SHOP_MANAGER, UserRole.ADMIN],
)
def test_non_customer_cannot_delete_vehicle(
    client, create_user, create_vehicle, role
):
    user = create_user(role=role)
    owner = create_user(phone="09121234568")
    vehicle = create_vehicle(owner=owner)

    response = client.delete(
        f"/vehicles/{vehicle.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 403

# Vehicle appointment history

def test_vehicle_appointment_history_requires_authentication(client):
    response = client.get("/vehicles/1/appointment-history")
    assert response.status_code == 401


def test_customer_can_get_vehicle_appointment_history(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment
):
    from app.modules.bookings.models import AppointmentStatus

    customer = create_user(phone="09121110001")
    vehicle = create_vehicle(owner=customer)
    workshop = create_history_workshop()

    expected_statuses = [
        AppointmentStatus.ATTENDED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.NO_SHOW,
        AppointmentStatus.BOOKED,
    ]

    for index, status in enumerate(expected_statuses):
        slot = create_history_slot(workshop, days_ahead=4 + index)
        create_history_appointment(
            vehicle, workshop, slot, status=status,
            shop_note=f"Note {status.value}",
        )

    response = client.get(
        f"/vehicles/{vehicle.id}/appointment-history",
        headers=auth_headers(customer),
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 4
    assert [item["status"] for item in data] == [
        status.value for status in reversed(expected_statuses)
    ]
    assert all(item["vehicle_id"] == vehicle.id for item in data)
    assert all(item["shop_id"] == workshop.id for item in data)
    assert all(item["shop_name"] == workshop.name for item in data)
    assert all(item["shop_note"] is not None for item in data)
    assert all("appointment_id" in item for item in data)
    assert all("slot_date" in item for item in data)
    assert all("start_time" in item and "end_time" in item for item in data)


def test_vehicle_appointment_history_returns_empty_list(
    client, create_user, create_vehicle
):
    customer = create_user(phone="09121110002")
    vehicle = create_vehicle(owner=customer)

    response = client.get(
        f"/vehicles/{vehicle.id}/appointment-history",
        headers=auth_headers(customer),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_customer_cannot_get_another_customers_vehicle_history(
    client, create_user, create_vehicle
):
    owner = create_user(phone="09121110003")
    another_customer = create_user(phone="09121110004")
    vehicle = create_vehicle(owner=owner)

    response = client.get(
        f"/vehicles/{vehicle.id}/appointment-history",
        headers=auth_headers(another_customer),
    )

    assert response.status_code == 404


def test_customer_cannot_get_soft_deleted_vehicle_history(
    client, create_user, create_vehicle
):
    from datetime import datetime, timezone

    customer = create_user()
    vehicle = create_vehicle(
        owner=customer,
        deleted_at=datetime.now(timezone.utc),
    )

    response = client.get(
        f"/vehicles/{vehicle.id}/appointment-history",
        headers=auth_headers(customer),
    )

    assert response.status_code == 404


@pytest.mark.parametrize("role", [UserRole.SHOP_MANAGER, UserRole.ADMIN])
def test_non_customer_cannot_get_vehicle_appointment_history(
    client, create_user, create_vehicle, role
):
    owner = create_user(phone="09121110005")
    vehicle = create_vehicle(owner=owner)
    user = create_user(phone="09121110006", role=role)

    response = client.get(
        f"/vehicles/{vehicle.id}/appointment-history",
        headers=auth_headers(user),
    )

    assert response.status_code == 403
