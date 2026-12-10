from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AppointmentCreate(BaseModel):
    vehicle_id: int = Field(gt=0)
    slot_id: int = Field(gt=0)
    customer_note: str | None = None


class AppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    vehicle_id: int
    shop_id: int
    slot_id: int
    status: Literal["BOOKED", "ATTENDED", "CANCELLED", "NO_SHOW"]
    customer_note: str | None
    shop_note: str | None
    created_at: datetime
    updated_at: datetime


class AppointmentCancel(BaseModel):
    cancel_reason: str | None = Field(default=None, max_length=500)


class AppointmentReschedule(BaseModel):
    new_slot_id: int = Field(gt=0)
