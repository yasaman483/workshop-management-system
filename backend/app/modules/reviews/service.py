from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.auth.models import UserRole
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.reviews.models import Review, ReviewReport, ReviewTarget
from app.modules.workshops.models import Workshop


class AppointmentNotReviewableError(Exception):
    """Raised when an appointment is not eligible for review."""


class ReviewNotAllowedError(Exception):
    """Raised when the user is not allowed to review the appointment."""


class DuplicateReviewError(Exception):
    """Raised when the user has already reviewed this appointment."""


def create_review(
    db: Session,
    reviewer_id: int,
    reviewer_role: UserRole,
    appointment_id: int,
    rating: int,
    comment: str | None,
) -> Review:
    appointment = db.scalar(
        select(Appointment).where(Appointment.id == appointment_id)
    )

    if appointment is None or appointment.status != AppointmentStatus.ATTENDED:
        raise AppointmentNotReviewableError('Appointment does not exist or is not attended.')

    if reviewer_role == UserRole.CUSTOMER:
        if appointment.customer_id != reviewer_id:
            raise ReviewNotAllowedError('You are not allowed to review this appointment.')
        target_type = ReviewTarget.SHOP

    elif reviewer_role == UserRole.SHOP_MANAGER:
        workshop = db.get(Workshop, appointment.shop_id)
        if workshop is None or workshop.manager_id != reviewer_id:
            raise ReviewNotAllowedError('You are not allowed to review this appointment.')
        target_type = ReviewTarget.CUSTOMER

    else:
        raise ReviewNotAllowedError('You are not allowed to review this appointment.')

    existing_review = db.scalar(
        select(Review.id).where(
            Review.appointment_id == appointment_id,
            Review.reviewer_id == reviewer_id,
            Review.target_type == target_type,
        )
    )
    if existing_review is not None:
        raise DuplicateReviewError('You have already reviewed this appointment.')

    review = Review(
        appointment_id=appointment_id,
        reviewer_id=reviewer_id,
        target_type=target_type,
        rating=rating,
        comment=comment,
    )

    try:
        db.add(review)
        db.commit()
        db.refresh(review)
    except IntegrityError as exc:
        db.rollback()
        existing_review = db.scalar(
            select(Review.id).where(
                Review.appointment_id == appointment_id,
                Review.reviewer_id == reviewer_id,
                Review.target_type == target_type,
            )
        )
        if existing_review is not None:
            raise DuplicateReviewError('You have already reviewed this appointment.') from exc
        raise

    return review


class ReviewNotFoundError(Exception):
    """Raised when the requested review does not exist."""


class DuplicateReportError(Exception):
    """Raised when the user has already reported this review."""


def create_review_report(
    db: Session,
    reporter_id: int,
    review_id: int,
    reason: str,
) -> ReviewReport:

    review = db.get(Review, review_id)
    if review is None:
        raise ReviewNotFoundError('Review not found.')

    existing_report = db.scalar(
        select(ReviewReport.id).where(
            ReviewReport.review_id == review_id,
            ReviewReport.reporter_id == reporter_id,
        )
    )
    if existing_report is not None:
        raise DuplicateReportError('You have already reported this review.')

    report = ReviewReport(
        review_id=review_id,
        reporter_id=reporter_id,
        reason=reason,
    )

    try:
        db.add(report)
        db.commit()
        db.refresh(report)
    except IntegrityError as exc:
        db.rollback()
        existing_report = db.scalar(
            select(ReviewReport.id).where(
                ReviewReport.review_id == review_id,
                ReviewReport.reporter_id == reporter_id,
            )
        )
        if existing_report is not None:
            raise DuplicateReportError('You have already reported this review.') from exc
        raise

    return report

@dataclass(frozen=True)
class WorkshopRating:
    average_rating: float
    review_count: int


def list_workshop_reviews(db: Session, workshop_id: int) -> list[Review]:
    return list(
        db.scalars(
            select(Review)
            .join(Appointment, Review.appointment_id == Appointment.id)
            .where(
                Appointment.shop_id == workshop_id,
                Review.target_type == ReviewTarget.SHOP,
                Review.is_hidden.is_(False),
            )
            .order_by(Review.created_at.desc(), Review.id.desc())
        ).all()
    )


def get_workshop_rating(db: Session, workshop_id: int) -> WorkshopRating:
    result = db.execute(
        select(
            func.coalesce(func.round(func.avg(Review.rating), 2), 0.0),
            func.count(Review.id),
        )
        .join(Appointment, Review.appointment_id == Appointment.id)
        .where(
            Appointment.shop_id == workshop_id,
            Review.target_type == ReviewTarget.SHOP,
            Review.is_hidden.is_(False),
        )
    ).one()

    return WorkshopRating(
        average_rating=float(result[0]),
        review_count=result[1],
    )