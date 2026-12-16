import pytest

from app.core.security import create_access_token
from app.modules.auth.models import UserRole
from app.modules.reviews.models import Review, ReviewReport
from app.modules.workshops.models import Workshop


def auth_headers(user):
    token = create_access_token(user.id, user.role.value)
    return {"Authorization": f"Bearer {token}"}


def test_customer_can_create_review_for_attended_appointment(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment
):
    customer = create_user(
        phone="09121110001",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer)
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    response = client.post(
        "/reviews",
        json={
            "appointment_id": appointment.id,
            "rating": 5,
            "comment": "Excellent service",
        },
        headers=auth_headers(customer),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["appointment_id"] == appointment.id
    assert data["reviewer_id"] == customer.id
    assert data["target_type"] == "SHOP"
    assert data["rating"] == 5
    assert data["comment"] == "Excellent service"


def test_workshop_manager_can_review_customer(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment
):
    customer = create_user(
        phone="09121110002",
        role=UserRole.CUSTOMER,
    )
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    vehicle = create_vehicle(owner=customer)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    manager = workshop.manager

    response = client.post(
        "/reviews",
        json={
            "appointment_id": appointment.id,
            "rating": 4,
            "comment": "Customer was cooperative",
        },
        headers=auth_headers(manager),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["appointment_id"] == appointment.id
    assert data["reviewer_id"] == manager.id
    assert data["target_type"] == "CUSTOMER"
    assert data["rating"] == 4


def test_review_creation_requires_authentication(client):
    response = client.post(
        "/reviews",
        json={
            "appointment_id": 1,
            "rating": 5,
            "comment": "Good",
        },
    )

    assert response.status_code == 401


def test_admin_cannot_create_review(
    client, create_user
):
    admin = create_user(
        phone="09121110003",
        role=UserRole.ADMIN,
    )

    response = client.post(
        "/reviews",
        json={
            "appointment_id": 1,
            "rating": 5,
        },
        headers=auth_headers(admin),
    )

    assert response.status_code == 403


def test_customer_cannot_create_review_for_another_customers_appointment(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment
):
    owner = create_user(
        phone="09121110004",
        role=UserRole.CUSTOMER,
    )
    another_customer = create_user(
        phone="09121110005",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=owner)
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    response = client.post(
        "/reviews",
        json={
            "appointment_id": appointment.id,
            "rating": 5,
        },
        headers=auth_headers(another_customer),
    )

    assert response.status_code == 403


def test_customer_cannot_create_duplicate_review(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment
):
    customer = create_user(
        phone="09121110006",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer)
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    payload = {
        "appointment_id": appointment.id,
        "rating": 5,
        "comment": "Great",
    }
    headers = auth_headers(customer)

    first_response = client.post(
        "/reviews",
        json=payload,
        headers=headers,
    )
    second_response = client.post(
        "/reviews",
        json=payload,
        headers=headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_create_review_validates_rating(
    client, create_user
):
    customer = create_user(
        phone="09121110007",
        role=UserRole.CUSTOMER,
    )

    response = client.post(
        "/reviews",
        json={
            "appointment_id": 1,
            "rating": 6,
        },
        headers=auth_headers(customer),
    )

    assert response.status_code == 422


def test_customer_can_list_workshop_reviews(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment, db_session
):
    customer = create_user(
        phone="09121110008",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer)
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    review = Review(
        appointment_id=appointment.id,
        reviewer_id=customer.id,
        target_type="SHOP",
        rating=5,
        comment="Very good",
    )
    db_session.add(review)
    db_session.commit()
    db_session.refresh(review)

    response = client.get(
        f"/workshops/{workshop.id}/reviews",
        headers=auth_headers(customer),
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == review.id
    assert data[0]["rating"] == 5


def test_workshop_reviews_endpoint_requires_authentication(client):
    response = client.get("/workshops/1/reviews")

    assert response.status_code == 401


def test_customer_can_get_workshop_rating(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment, db_session
):
    customer = create_user(
        phone="09121110009",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer)
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    db_session.add(
        Review(
            appointment_id=appointment.id,
            reviewer_id=customer.id,
            target_type="SHOP",
            rating=4,
        )
    )
    db_session.commit()

    response = client.get(
        f"/workshops/{workshop.id}/rating",
        headers=auth_headers(customer),
    )

    assert response.status_code == 200
    assert response.json() == {
        "average_rating": 4.0,
        "review_count": 1,
    }


def test_user_can_report_review(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment, db_session
):
    customer = create_user(
        phone="09121110010",
        role=UserRole.CUSTOMER,
    )
    reporter = create_user(
        phone="09121110011",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer)
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    review = Review(
        appointment_id=appointment.id,
        reviewer_id=customer.id,
        target_type="SHOP",
        rating=1,
        comment="Inappropriate content",
    )
    db_session.add(review)
    db_session.commit()
    db_session.refresh(review)

    response = client.post(
        f"/reviews/{review.id}/reports",
        json={"reason": "Inappropriate content"},
        headers=auth_headers(reporter),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["review_id"] == review.id
    assert data["reporter_id"] == reporter.id
    assert data["reason"] == "Inappropriate content"
    assert data["status"] == "PENDING"


def test_user_cannot_report_same_review_twice(
    client, create_user, create_vehicle, create_history_workshop,
    create_history_slot, create_history_appointment, db_session
):
    customer = create_user(
        phone="09121110012",
        role=UserRole.CUSTOMER,
    )
    reporter = create_user(
        phone="09121110013",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer)
    workshop = create_history_workshop()
    slot = create_history_slot(workshop=workshop)
    appointment = create_history_appointment(
        vehicle=vehicle,
        workshop=workshop,
        slot=slot,
    )

    review = Review(
        appointment_id=appointment.id,
        reviewer_id=customer.id,
        target_type="SHOP",
        rating=1,
    )
    db_session.add(review)
    db_session.commit()
    db_session.refresh(review)

    payload = {"reason": "Inappropriate"}
    headers = auth_headers(reporter)

    first_response = client.post(
        f"/reviews/{review.id}/reports",
        json=payload,
        headers=headers,
    )
    second_response = client.post(
        f"/reviews/{review.id}/reports",
        json=payload,
        headers=headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_report_creation_requires_authentication(client):
    response = client.post(
        "/reviews/1/reports",
        json={"reason": "Inappropriate"},
    )

    assert response.status_code == 401


def test_user_cannot_report_nonexistent_review(client, create_user):
    reporter = create_user(
        phone="09121110014",
        role=UserRole.CUSTOMER,
    )

    response = client.post(
        "/reviews/999999/reports",
        json={"reason": "Inappropriate"},
        headers=auth_headers(reporter),
    )

    assert response.status_code == 404