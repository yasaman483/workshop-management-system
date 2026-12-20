from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.modules.auth.dependencies import get_current_user, require_role
from app.db.session import get_db
from app.modules.auth.models import User, UserRole
from app.modules.reviews.schemas import (
    CustomerReviewHistory,
    PublicWorkshopReview,
    ReviewCreate,
    ReviewResponse,
    ReviewReportCreate,
    ReviewReportResponse,
    WorkshopRatingResponse,
)
from app.modules.reviews.service import (
    AppointmentNotReviewableError,
    ReviewNotAllowedError,
    DuplicateReviewError,
    ReviewNotFoundError,
    DuplicateReportError,
    create_review,
    create_review_report,
    list_workshop_reviews,
    get_customer_review_history,
    get_workshop_rating,
)


router = APIRouter(tags=["Reviews"])


@router.post(
    "/reviews",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_review_endpoint(
    payload: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(UserRole.CUSTOMER, UserRole.SHOP_MANAGER)
    ),
):
    try:
        return create_review(
            db=db,
            reviewer_id=current_user.id,
            reviewer_role=current_user.role,
            appointment_id=payload.appointment_id,
            rating=payload.rating,
            comment=payload.comment,
            target=payload.target_type,
        )
    except AppointmentNotReviewableError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except ReviewNotAllowedError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(error),
        ) from error
    except DuplicateReviewError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "/appointments/{appointment_id}/customer-reviews",
    response_model=CustomerReviewHistory,
    responses={404: {"description": "No accessible active appointment"}},
)
def customer_review_history(
    appointment_id: Annotated[int, Path(gt=0)],
    response: Response,
    db: Session = Depends(get_db),
    manager: User = Depends(require_role(UserRole.SHOP_MANAGER)),
):
    """Show visible customer reviews to the manager of the booked workshop."""
    history = get_customer_review_history(db, appointment_id, manager.id)
    if history is None:
        raise HTTPException(status_code=404, detail="Active appointment not found")
    response.headers["Cache-Control"] = "private, no-store"
    return history


@router.get(
    "/workshops/{workshop_id}/reviews",
    response_model=list[PublicWorkshopReview],
)
def get_workshop_reviews_endpoint(
    workshop_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    return list_workshop_reviews(
        db=db,
        workshop_id=workshop_id,
    )


@router.get(
    "/workshops/{workshop_id}/rating",
    response_model=WorkshopRatingResponse,
)
def get_workshop_rating_endpoint(
    workshop_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    rating = get_workshop_rating(
        db=db,
        workshop_id=workshop_id,
    )

    return {
        "average_rating": rating.average_rating,
        "review_count": rating.review_count,
    }


@router.post(
    "/reviews/{review_id}/reports",
    response_model=ReviewReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_review_report_endpoint(
    review_id: Annotated[int, Path(gt=0)],
    payload: ReviewReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return create_review_report(
            db=db,
            reporter_id=current_user.id,
            review_id=review_id,
            reason=payload.reason,
        )
    except ReviewNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except DuplicateReportError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

@router.get("/reviews/received", response_model=list[ReviewResponse])
def received_reviews(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from sqlalchemy import select
    from app.modules.bookings.models import Appointment
    from app.modules.reviews.models import Review, ReviewTarget
    from app.modules.workshops.models import Workshop

    query = select(Review).join(Appointment).where(Review.is_hidden.is_(False))
    if user.role == UserRole.CUSTOMER:
        query = query.where(Appointment.customer_id == user.id, Review.target_type == ReviewTarget.CUSTOMER)
    elif user.role == UserRole.SHOP_MANAGER:
        query = query.join(Workshop, Appointment.shop_id == Workshop.id).where(
            ((Workshop.manager_id == user.id) & (Review.target_type == ReviewTarget.SHOP)))
    else:
        return []
    return db.scalars(query.order_by(Review.id.desc())).all()
