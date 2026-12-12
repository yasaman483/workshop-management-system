import pytest
from pydantic import ValidationError

from app.modules.reviews.schemas import (
    ReviewCreate,
    ReviewResponse,
    ReviewReportCreate,
)


def test_review_create_accepts_valid_data():
    review = ReviewCreate(
        appointment_id=10,
        rating=5,
        comment="کیفیت خدمات عالی بود.",
    )

    assert review.appointment_id == 10
    assert review.rating == 5
    assert review.comment == "کیفیت خدمات عالی بود."


def test_review_create_allows_optional_comment():
    review = ReviewCreate(
        appointment_id=10,
        rating=4,
    )

    assert review.comment is None


@pytest.mark.parametrize("rating", [0, -1, 6, 10])
def test_review_create_rejects_rating_outside_one_to_five(rating):
    with pytest.raises(ValidationError):
        ReviewCreate(
            appointment_id=10,
            rating=rating,
        )


def test_review_create_rejects_non_positive_appointment_id():
    with pytest.raises(ValidationError):
        ReviewCreate(
            appointment_id=0,
            rating=5,
        )


def test_review_create_does_not_accept_reviewer_id():
    review = ReviewCreate(
        appointment_id=10,
        rating=5,
        reviewer_id=99,
    )

    assert not hasattr(review, "reviewer_id")


def test_review_response_supports_database_attributes():
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)

    review = ReviewResponse(
        id=1,
        appointment_id=10,
        reviewer_id=20,
        target_type="SHOP",
        rating=5,
        comment=None,
        is_hidden=False,
        created_at=now,
        updated_at=now,
    )

    assert review.id == 1
    assert review.target_type == "SHOP"


def test_review_report_create_accepts_valid_data():
    report = ReviewReportCreate(
        reason="محتوای نامناسب",
    )

    assert report.reason == "محتوای نامناسب"
    assert not hasattr(report, "review_id")


def test_review_report_create_requires_reason():
    with pytest.raises(ValidationError):
        ReviewReportCreate()

def test_review_report_create_does_not_accept_reporter_id():
    report = ReviewReportCreate(
        review_id=15,
        reason="محتوای نامناسب",
        reporter_id=99,
    )

    assert not hasattr(report, "reporter_id")
