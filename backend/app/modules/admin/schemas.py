from pydantic import BaseModel, ConfigDict

from app.modules.auth.models import UserRole
from app.modules.auth.schemas import UserBase, UserResponse

from datetime import datetime

from typing import Annotated
from pydantic import BaseModel, ConfigDict, StringConstraints


class AdminCreate(UserBase):
    pass

class AdminProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: str
    role: UserRole


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    page_size: int


class AdminUserDetail(UserResponse):
    last_login_at: datetime | None = None
    locked_until: datetime | None = None

class WorkshopDeactivate(BaseModel):
    reason: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]


class AdminWorkshop(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    manager_id: int
    name: str
    phone: str
    city_id: int
    is_active: bool
    deactivated_at: datetime | None = None
    deactivation_reason: str | None = None