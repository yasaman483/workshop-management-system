from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReviewCreate(BaseModel):
    target_type: Literal["SHOP", "CUSTOMER"] | None = None
    appointment_id: int = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    comment: str | None = None


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    appointment_id: int
    reviewer_id: int
    target_type: Literal["SHOP", "CUSTOMER"]
    rating: int
    comment: str | None
    is_hidden: bool
    created_at: datetime
    updated_at: datetime


class ReviewReportCreate(BaseModel):
    reason: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class ReviewReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    review_id: int
    reporter_id: int
    reason: str
    status: Literal["PENDING", "UPHELD", "DISMISSED"]
    created_at: datetime


class WorkshopRatingResponse(BaseModel):
    average_rating: float
    review_count: int


class PublicWorkshopReview(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rating: int
    comment: str | None
    created_at: datetime


class CustomerReviewItem(BaseModel):
    workshop_name: str
    rating: int
    comment: str | None
    created_at: datetime


class CustomerReviewHistory(BaseModel):
    customer_id: int
    first_name: str
    last_name: str
    average_rating: float | None
    review_count: int
    reviews: list[CustomerReviewItem]
