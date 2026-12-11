import pytest

from app.modules.auth.models import UserRole
from app.modules.bookings.models import AppointmentStatus
from app.modules.reviews import service


def test_customer_can_review_own_attended_appointment(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    vehicle = create_vehicle(
        owner=customer,
        model=create_vehicle_model(),
    )
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    review = service.create_review(
        db_session, customer.id, UserRole.CUSTOMER,
        appointment.id, 5, "Excellent service",
    )

    assert review.appointment_id == appointment.id
    assert review.reviewer_id == customer.id
    assert review.target_type.value == "SHOP"
    assert review.rating == 5


def test_workshop_manager_can_review_customer_of_own_attended_appointment(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    vehicle = create_vehicle(owner=customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    review = service.create_review(
        db_session, workshop.manager_id, UserRole.SHOP_MANAGER,
        appointment.id, 4, "Respectful customer",
    )

    assert review.appointment_id == appointment.id
    assert review.reviewer_id == workshop.manager_id
    assert review.target_type.value == "CUSTOMER"
    assert review.rating == 4


def test_customer_cannot_review_non_attended_appointment(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    vehicle = create_vehicle(owner=customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(
        vehicle, workshop, slot, status=AppointmentStatus.BOOKED,
    )

    with pytest.raises(service.AppointmentNotReviewableError):
        service.create_review(
            db_session, customer.id, UserRole.CUSTOMER,
            appointment.id, 5, None,
        )


def test_customer_cannot_review_another_customers_appointment(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    another_customer = create_user(
        phone="09129998888", role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=another_customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    with pytest.raises(service.ReviewNotAllowedError):
        service.create_review(
            db_session, customer.id, UserRole.CUSTOMER,
            appointment.id, 5, None,
        )


def test_other_workshop_manager_cannot_review_customer(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    vehicle = create_vehicle(owner=customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    another_workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    with pytest.raises(service.ReviewNotAllowedError):
        service.create_review(
            db_session, another_workshop.manager_id, UserRole.SHOP_MANAGER,
            appointment.id, 4, None,
        )


def test_duplicate_review_is_rejected(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    vehicle = create_vehicle(owner=customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    service.create_review(
        db_session, customer.id, UserRole.CUSTOMER,
        appointment.id, 5, None,
    )

    with pytest.raises(service.DuplicateReviewError):
        service.create_review(
            db_session, customer.id, UserRole.CUSTOMER,
            appointment.id, 4, "Second review",
        )


def test_admin_cannot_create_review(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    admin = create_user(
        phone="09128887777",
        role=UserRole.ADMIN,
    )
    customer = create_user(
        phone="09128887778",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    with pytest.raises(service.ReviewNotAllowedError):
        service.create_review(
            db_session, admin.id, UserRole.ADMIN,
            appointment.id, 5, "Admin review",
        )


def test_review_cannot_be_created_for_nonexistent_appointment(
    db_session, create_user,
):
    customer = create_user(role=UserRole.CUSTOMER)

    with pytest.raises(service.AppointmentNotReviewableError):
        service.create_review(
            db_session, customer.id, UserRole.CUSTOMER,
            999999, 5, None,
        )


def test_user_can_report_an_existing_review(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    reporter = create_user(
        phone="09128887779",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    review = service.create_review(
        db_session, customer.id, UserRole.CUSTOMER,
        appointment.id, 1, "Inappropriate content",
    )

    report = service.create_review_report(
        db_session, reporter.id, review.id, "Inappropriate content",
    )

    assert report.review_id == review.id
    assert report.reporter_id == reporter.id
    assert report.reason == "Inappropriate content"
    assert report.status.value == "PENDING"


def test_user_cannot_report_same_review_twice(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    customer = create_user(role=UserRole.CUSTOMER)
    reporter = create_user(
        phone="09128887780",
        role=UserRole.CUSTOMER,
    )
    vehicle = create_vehicle(owner=customer, model=create_vehicle_model())
    workshop = create_history_workshop()
    slot = create_history_slot(workshop)
    appointment = create_history_appointment(vehicle, workshop, slot)

    review = service.create_review(
        db_session, customer.id, UserRole.CUSTOMER,
        appointment.id, 1, "Review to report",
    )

    service.create_review_report(
        db_session, reporter.id, review.id, "First report",
    )

    with pytest.raises(service.DuplicateReportError):
        service.create_review_report(
            db_session, reporter.id, review.id, "Second report",
        )


def test_user_cannot_report_nonexistent_review(db_session, create_user):
    reporter = create_user(role=UserRole.CUSTOMER)

    with pytest.raises(service.ReviewNotFoundError):
        service.create_review_report(
            db_session, reporter.id, 999999, "Invalid review",
        )


def test_list_workshop_reviews_excludes_hidden_reviews(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    workshop = create_history_workshop()
    reviews_to_hide = []

    for index in range(2):
        customer = create_user(
            phone=f"0912555666{index}",
            role=UserRole.CUSTOMER,
        )
        vehicle = create_vehicle(
            owner=customer,
            model=create_vehicle_model(),
            plate_serial=f"{200 + index}",
        )
        slot = create_history_slot(workshop, days_ahead=3 + index)
        appointment = create_history_appointment(vehicle, workshop, slot)

        review = service.create_review(
            db_session,
            customer.id,
            UserRole.CUSTOMER,
            appointment.id,
            5 - index,
            f"Review {index}",
        )
        reviews_to_hide.append(review)

    reviews_to_hide[1].is_hidden = True
    db_session.commit()

    reviews = service.list_workshop_reviews(db_session, workshop.id)

    assert len(reviews) == 1
    assert reviews[0].id == reviews_to_hide[0].id

def test_get_workshop_rating_returns_average_and_count(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    workshop = create_history_workshop()
    ratings = [5, 3]

    for index, rating in enumerate(ratings):
        customer = create_user(
            phone=f"0912777666{index}",
            role=UserRole.CUSTOMER,
        )
        vehicle = create_vehicle(
            owner=customer,
            model=create_vehicle_model(),
            plate_serial=f"{100 + index}",
        )
        slot = create_history_slot(workshop, days_ahead=3 + index)
        appointment = create_history_appointment(vehicle, workshop, slot)

        service.create_review(
            db_session, customer.id, UserRole.CUSTOMER,
            appointment.id, rating, None,
        )

    result = service.get_workshop_rating(db_session, workshop.id)

    assert result.average_rating == 4
    assert result.review_count == 2


def test_get_workshop_rating_returns_zero_when_no_reviews(db_session, create_history_workshop):
    workshop = create_history_workshop()

    result = service.get_workshop_rating(db_session, workshop.id)

    assert result.average_rating == 0
    assert result.review_count == 0


def test_get_workshop_rating_excludes_hidden_reviews(
    db_session, create_user, create_vehicle_model, create_vehicle,
    create_history_workshop, create_history_slot, create_history_appointment,
):
    workshop = create_history_workshop()
    reviews = []

    for index, rating in enumerate([5, 1]):
        customer = create_user(
            phone=f"0912333444{index}",
            role=UserRole.CUSTOMER,
        )
        vehicle = create_vehicle(
            owner=customer,
            model=create_vehicle_model(),
            plate_serial=f"{300 + index}",
        )
        slot = create_history_slot(workshop, days_ahead=5 + index)
        appointment = create_history_appointment(vehicle, workshop, slot)
        reviews.append(service.create_review(
            db_session, customer.id, UserRole.CUSTOMER,
            appointment.id, rating, None,
        ))

    reviews[1].is_hidden = True
    db_session.commit()

    result = service.get_workshop_rating(db_session, workshop.id)

    assert result.average_rating == 5
    assert result.review_count == 1
