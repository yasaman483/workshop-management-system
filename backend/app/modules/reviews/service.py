from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.auth.models import User, UserRole
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.notifications.events import notify_admins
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
    target: str | None = None,
) -> Review:
    appointment = db.scalar(select(Appointment).where(Appointment.id == appointment_id))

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

    if target and target != target_type.value:
        raise ReviewNotAllowedError("Invalid review subject")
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
        notify_admins(db, "گزارش نظر", f"گزارش جدید درباره نظر شماره {review_id}")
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


def _visible_shop_filters(workshop_id: int):
    """The public list and its rating must cover the same reviews."""
    return (
        Appointment.shop_id == workshop_id,
        Review.target_type == ReviewTarget.SHOP,
        Review.is_hidden.is_(False),
    )


def list_workshop_reviews(db: Session, workshop_id: int) -> list[Review]:
    return list(
        db.scalars(
            select(Review)
            .join(Appointment, Review.appointment_id == Appointment.id)
            .where(
                *_visible_shop_filters(workshop_id),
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
            *_visible_shop_filters(workshop_id),
        )
    ).one()

    return WorkshopRating(
        average_rating=float(result[0]),
        review_count=result[1],
    )


def get_customer_review_history(db: Session, appointment_id: int, manager_id: int) -> dict | None:
    """Check access and read visible history in the same database snapshot."""
    allowed = (
        select(User.id.label("customer_id"), User.first_name, User.last_name)
        .select_from(Appointment)
        .join(Workshop, Workshop.id == Appointment.shop_id)
        .join(User, User.id == Appointment.customer_id)
        .where(
            Appointment.id == appointment_id,
            Appointment.status == AppointmentStatus.BOOKED,
            Workshop.manager_id == manager_id,
            Workshop.is_active.is_(True),
        )
        .subquery()
    )
    history = (
        select(
            Appointment.customer_id,
            Review.id,
            Workshop.name.label("workshop_name"),
            Review.rating,
            Review.comment,
            Review.created_at,
        )
        .select_from(Review)
        .join(Appointment, Appointment.id == Review.appointment_id)
        .join(Workshop, Workshop.id == Appointment.shop_id)
        .where(
            Review.target_type == ReviewTarget.CUSTOMER,
            Review.is_hidden.is_(False),
            Appointment.status == AppointmentStatus.ATTENDED,
        )
        .subquery()
    )
    # An authorized customer with no history still gets a summary.
    rows = db.execute(
        select(
            allowed,
            history.c.id,
            history.c.workshop_name,
            history.c.rating,
            history.c.comment,
            history.c.created_at,
        )
        .outerjoin(history, history.c.customer_id == allowed.c.customer_id)
        .order_by(history.c.created_at.desc(), history.c.id.desc())
    ).all()
    if not rows:
        return None

    reviews = [
        dict(
            workshop_name=row.workshop_name,
            rating=row.rating,
            comment=row.comment,
            created_at=row.created_at,
        )
        for row in rows
        if row.id is not None
    ]
    count = len(reviews)
    return {
        "customer_id": rows[0].customer_id,
        "first_name": rows[0].first_name,
        "last_name": rows[0].last_name,
        "average_rating": round(sum(r["rating"] for r in reviews) / count, 2) if count else None,
        "review_count": count,
        "reviews": reviews,
    }


def list_received_reviews(db: Session, user: User) -> list[Review]:
    query = select(Review).join(Appointment).where(Review.is_hidden.is_(False))
    if user.role == UserRole.CUSTOMER:
        query = query.where(
            Appointment.customer_id == user.id, Review.target_type == ReviewTarget.CUSTOMER
        )
    elif user.role == UserRole.SHOP_MANAGER:
        query = query.join(Workshop, Appointment.shop_id == Workshop.id).where(
            Workshop.manager_id == user.id, Review.target_type == ReviewTarget.SHOP
        )
    else:
        return []
    return list(db.scalars(query.order_by(Review.id.desc())))
