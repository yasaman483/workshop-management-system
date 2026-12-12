from datetime import date, time, timedelta, datetime, timezone
from zoneinfo import ZoneInfo
import pytest

from app.core.security import create_access_token
from app.modules.auth.models import UserRole


def auth_headers(user):
    token = create_access_token(user.id, user.role.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def booking_context(db_session, create_user):
    from app.modules.vehicles.models import (
        Vehicle,
        VehicleBrand,
        VehicleModel,
        VehicleType,
    )
    from app.modules.workshops.models import (
        City,
        Province,
        Workshop,
        TimeSlot,
        SlotStatus,
    )

    customer = create_user(phone="09121111111")
    manager = create_user(
        phone="09122222222",
        role=UserRole.SHOP_MANAGER,
    )

    brand = VehicleBrand(name="Booking Test Brand")
    db_session.add(brand)
    db_session.flush()

    model = VehicleModel(
        brand_id=brand.id,
        name="Booking Test Model",
        vehicle_type=VehicleType.CAR,
    )
    db_session.add(model)
    db_session.flush()

    vehicle = Vehicle(
        owner_id=customer.id,
        model_id=model.id,
        plate_left="12",
        plate_letter="الف",
        plate_serial="345",
        plate_region="67",
    )
    db_session.add(vehicle)

    province = Province(name="Booking Router Test Province")
    db_session.add(province)
    db_session.flush()

    city = City(name="Tehran", province_id=province.id)
    db_session.add(city)
    db_session.flush()

    workshop = Workshop(
        manager_id=manager.id,
        name="Booking Test Workshop",
        phone="02112345678",
        city_id=city.id,
        address="Tehran",
        latitude=35.7,
        longitude=51.4,
        is_active=True,
        change_deadline_hours=12,
    )
    db_session.add(workshop)
    db_session.flush()

    slot = TimeSlot(
        shop_id=workshop.id,
        template_id=None,
        slot_date=date.today() + timedelta(days=3),
        start_time=time(8, 0),
        end_time=time(12, 0),
        capacity=2,
        status=SlotStatus.OPEN,
    )
    db_session.add(slot)
    db_session.commit()

    db_session.refresh(vehicle)
    db_session.refresh(workshop)
    db_session.refresh(slot)

    def make_vehicle(serial):
        new_vehicle = Vehicle(
            owner_id=customer.id,
            model_id=model.id,
            plate_left="12",
            plate_letter="الف",
            plate_serial=serial,
            plate_region="67",
        )
        db_session.add(new_vehicle)
        db_session.commit()
        db_session.refresh(new_vehicle)
        return new_vehicle

    def make_slot(
        *,
        slot_date=None,
        capacity=2,
        status=SlotStatus.OPEN,
        workshop_id=None,
    ):
        new_slot = TimeSlot(
            shop_id=workshop_id or workshop.id,
            template_id=None,
            slot_date=slot_date or date.today() + timedelta(days=4),
            start_time=time(8, 0),
            end_time=time(12, 0),
            capacity=capacity,
            status=status,
        )
        db_session.add(new_slot)
        db_session.commit()
        db_session.refresh(new_slot)
        return new_slot

    return {
        "customer": customer,
        "manager": manager,
        "vehicle": vehicle,
        "workshop": workshop,
        "slot": slot,
        "make_vehicle": make_vehicle,
        "make_slot": make_slot,
    }


def appointment_payload(vehicle_id, slot_id, **overrides):
    payload = {
        "vehicle_id": vehicle_id,
        "slot_id": slot_id,
    }
    payload.update(overrides)
    return payload


# Authentication and authorization

def test_create_appointment_requires_authentication(
    client, booking_context
):
    context = booking_context
    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
        ),
    )
    assert response.status_code == 401


@pytest.mark.parametrize(
    "role",
    [UserRole.SHOP_MANAGER, UserRole.ADMIN],
)
def test_non_customer_cannot_create_appointment(
    client, create_user, booking_context, role
):
    user = create_user(
        phone="09123333333",
        role=role,
    )
    context = booking_context

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
        ),
        headers=auth_headers(user),
    )

    assert response.status_code == 403


# Request validation

@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"vehicle_id": 1},
        {"slot_id": 1},
        {"vehicle_id": "invalid", "slot_id": 1},
        {"vehicle_id": 1, "slot_id": "invalid"},
        {"vehicle_id": 0, "slot_id": 1},
        {"vehicle_id": 1, "slot_id": 0},
    ],
)
def test_create_appointment_rejects_invalid_payload(
    client, create_user, payload
):
    user = create_user()

    response = client.post(
        "/appointments",
        json=payload,
        headers=auth_headers(user),
    )

    assert response.status_code == 422


# Vehicle ownership and availability

def test_create_appointment_rejects_nonexistent_vehicle(
    client, booking_context
):
    context = booking_context

    response = client.post(
        "/appointments",
        json=appointment_payload(
            999999,
            context["slot"].id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404


def test_customer_cannot_book_another_users_vehicle(
    client, create_user, booking_context, db_session
):
    from app.modules.vehicles.models import Vehicle

    context = booking_context
    another_customer = create_user(phone="09124444444")

    foreign_vehicle = Vehicle(
        owner_id=another_customer.id,
        model_id=context["vehicle"].model_id,
        plate_left="34",
        plate_letter="ب",
        plate_serial="111",
        plate_region="67",
    )
    db_session.add(foreign_vehicle)
    db_session.commit()
    db_session.refresh(foreign_vehicle)

    response = client.post(
        "/appointments",
        json=appointment_payload(
            foreign_vehicle.id,
            context["slot"].id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404


def test_create_appointment_rejects_soft_deleted_vehicle(
    client, booking_context, db_session
):
    context = booking_context
    context["vehicle"].deleted_at = datetime.now(timezone.utc)
    db_session.commit()

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404


# Slot validation

def test_create_appointment_rejects_nonexistent_slot(
    client, booking_context
):
    context = booking_context

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            999999,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404


def test_create_appointment_rejects_blocked_slot(
    client, booking_context
):
    from app.modules.workshops.models import SlotStatus

    context = booking_context
    blocked_slot = context["make_slot"](
        status=SlotStatus.BLOCKED,
    )

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            blocked_slot.id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 409


def test_create_appointment_rejects_past_slot(
    client, booking_context
):
    context = booking_context
    past_slot = context["make_slot"](
        slot_date=date.today() - timedelta(days=2),
    )

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            past_slot.id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 409


def test_create_appointment_rejects_inactive_workshop(
    client, booking_context, db_session
):
    context = booking_context
    context["workshop"].is_active = False
    context["workshop"].deactivated_at = datetime.now(ZoneInfo("UTC"))
    db_session.commit()

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 409


# Booking rules

def test_customer_cannot_have_two_active_appointments_for_same_vehicle(
    client, booking_context
):
    context = booking_context
    first_response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
        ),
        headers=auth_headers(context["customer"]),
    )
    assert first_response.status_code == 201

    another_slot = context["make_slot"]()

    second_response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            another_slot.id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert second_response.status_code == 409


def test_create_appointment_rejects_full_slot(
    client, booking_context
):
    context = booking_context
    full_slot = context["make_slot"](capacity=1)

    first_vehicle_response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            full_slot.id,
        ),
        headers=auth_headers(context["customer"]),
    )
    assert first_vehicle_response.status_code == 201

    second_vehicle = context["make_vehicle"]("346")

    second_response = client.post(
        "/appointments",
        json=appointment_payload(
            second_vehicle.id,
            full_slot.id,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert second_response.status_code == 409


# Successful registration

def test_customer_can_create_appointment(
    client, booking_context
):
    context = booking_context

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
            customer_note="لطفاً خودرو بررسی اولیه شود",
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 201

    data = response.json()
    assert data["vehicle_id"] == context["vehicle"].id
    assert data["slot_id"] == context["slot"].id
    assert data["shop_id"] == context["workshop"].id
    assert data["status"] == "BOOKED"
    assert data["customer_note"] == "لطفاً خودرو بررسی اولیه شود"


def test_create_appointment_uses_authenticated_customer_id(
    client, booking_context, db_session
):
    context = booking_context

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
            customer_id=999999,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 201

    from app.modules.bookings.models import Appointment

    appointment = db_session.get(
        Appointment,
        response.json()["id"],
    )

    assert appointment.customer_id == context["customer"].id


def test_create_appointment_does_not_accept_client_supplied_shop_id(
    client, booking_context
):
    context = booking_context

    response = client.post(
        "/appointments",
        json=appointment_payload(
            context["vehicle"].id,
            context["slot"].id,
            shop_id=999999,
        ),
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 201
    assert response.json()["shop_id"] == context["workshop"].id

def test_customer_can_list_only_own_appointments(
    client, booking_context, db_session, create_user
):
    from app.modules.bookings.models import Appointment
    from app.modules.vehicles.models import Vehicle

    context = booking_context

    # Create an appointment for the authenticated customer
    own_appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(own_appointment)

    # Create another customer and their vehicle
    another_customer = create_user(phone="09125555555")

    another_vehicle = Vehicle(
        owner_id=another_customer.id,
        model_id=context["vehicle"].model_id,
        plate_left="34",
        plate_letter="ب",
        plate_serial="555",
        plate_region="67",
    )
    db_session.add(another_vehicle)
    db_session.flush()

    # Create an appointment for the other customer
    foreign_appointment = Appointment(
        customer_id=another_customer.id,
        vehicle_id=another_vehicle.id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(foreign_appointment)

    db_session.commit()
    db_session.refresh(own_appointment)
    db_session.refresh(foreign_appointment)

    response = client.get(
        "/appointments",
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == own_appointment.id
    assert data[0]["customer_id"] == context["customer"].id
    assert data[0]["id"] != foreign_appointment.id


def test_list_appointments_requires_authentication(client):
    response = client.get("/appointments")

    assert response.status_code == 401
def test_customer_can_get_own_appointment_details(
    client, booking_context, db_session
):
    from app.modules.bookings.models import Appointment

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

    response = client.get(
        f"/appointments/{appointment.id}",
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 200
    assert response.json()["id"] == appointment.id
    assert response.json()["customer_id"] == context["customer"].id


def test_customer_cannot_get_another_customers_appointment(
    client, booking_context, db_session, create_user
):
    from app.modules.bookings.models import Appointment
    from app.modules.vehicles.models import Vehicle

    context = booking_context
    another_customer = create_user(phone="09125555555")

    another_vehicle = Vehicle(
        owner_id=another_customer.id,
        model_id=context["vehicle"].model_id,
        plate_left="34",
        plate_letter="ب",
        plate_serial="555",
        plate_region="67",
    )
    db_session.add(another_vehicle)
    db_session.flush()

    appointment = Appointment(
        customer_id=another_customer.id,
        vehicle_id=another_vehicle.id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()

    response = client.get(
        f"/appointments/{appointment.id}",
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404

def test_customer_can_cancel_own_appointment(
    client, booking_context, db_session
):
    from app.modules.bookings.models import Appointment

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

    response = client.post(
        f"/appointments/{appointment.id}/cancel",
        json={"cancel_reason": "Changed my plans"},
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"



def test_cancel_rejects_reason_longer_than_500_characters(
    client, booking_context, db_session
):
    from app.modules.bookings.models import Appointment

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

    response = client.post(
        f"/appointments/{appointment.id}/cancel",
        json={"cancel_reason": "x" * 501},
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 422

def test_customer_cannot_cancel_another_customers_appointment(
    client, booking_context, db_session, create_user
):
    from app.modules.bookings.models import Appointment
    from app.modules.vehicles.models import Vehicle

    context = booking_context
    another_customer = create_user(phone="09125555555")

    another_vehicle = Vehicle(
        owner_id=another_customer.id,
        model_id=context["vehicle"].model_id,
        plate_left="34",
        plate_letter="ب",
        plate_serial="555",
        plate_region="67",
    )
    db_session.add(another_vehicle)
    db_session.flush()

    appointment = Appointment(
        customer_id=another_customer.id,
        vehicle_id=another_vehicle.id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()

    response = client.post(
        f"/appointments/{appointment.id}/cancel",
        json={"cancel_reason": "Not mine"},
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404


# Appointment rescheduling

def test_customer_can_reschedule_own_appointment(
    client, booking_context, db_session
):
    from app.modules.bookings.models import Appointment

    context = booking_context
    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    new_slot = context["make_slot"](
        slot_date=date.today() + timedelta(days=4),
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    response = client.post(
        f"/appointments/{appointment.id}/reschedule",
        json={"new_slot_id": new_slot.id},
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 200
    assert response.json()["slot_id"] == new_slot.id
    assert response.json()["status"] == "BOOKED"


def test_customer_cannot_reschedule_another_customers_appointment(
    client, booking_context, db_session, create_user
):
    from app.modules.bookings.models import Appointment
    from app.modules.vehicles.models import Vehicle

    context = booking_context
    another_customer = create_user(phone="09125555555")
    another_vehicle = Vehicle(
        owner_id=another_customer.id,
        model_id=context["vehicle"].model_id,
        plate_left="34",
        plate_letter="ب",
        plate_serial="555",
        plate_region="67",
    )
    db_session.add(another_vehicle)
    db_session.flush()

    appointment = Appointment(
        customer_id=another_customer.id,
        vehicle_id=another_vehicle.id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    db_session.add(appointment)
    db_session.commit()

    new_slot = context["make_slot"](
        slot_date=date.today() + timedelta(days=4),
    )
    response = client.post(
        f"/appointments/{appointment.id}/reschedule",
        json={"new_slot_id": new_slot.id},
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404


def test_reschedule_rejects_missing_slot(
    client, booking_context, db_session
):
    from app.modules.bookings.models import Appointment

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

    response = client.post(
        f"/appointments/{appointment.id}/reschedule",
        json={"new_slot_id": 999999},
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 404


def test_reschedule_rejects_blocked_slot(
    client, booking_context, db_session
):
    from app.modules.bookings.models import Appointment
    from app.modules.workshops.models import SlotStatus

    context = booking_context
    appointment = Appointment(
        customer_id=context["customer"].id,
        vehicle_id=context["vehicle"].id,
        shop_id=context["workshop"].id,
        slot_id=context["slot"].id,
    )
    blocked_slot = context["make_slot"](
        slot_date=date.today() + timedelta(days=4),
        status=SlotStatus.BLOCKED,
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    response = client.post(
        f"/appointments/{appointment.id}/reschedule",
        json={"new_slot_id": blocked_slot.id},
        headers=auth_headers(context["customer"]),
    )

    assert response.status_code == 409
