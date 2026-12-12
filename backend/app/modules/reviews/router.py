from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.modules.auth.dependencies import get_current_user, require_role
from app.db.session import get_db
from app.modules.auth.models import User, UserRole
from app.modules.reviews.schemas import (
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
    "/workshops/{workshop_id}/reviews",
    response_model=list[ReviewResponse],
)
def get_workshop_reviews_endpoint(
    workshop_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
    current_user: User = Depends(get_current_user),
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