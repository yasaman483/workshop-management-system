from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.modules.auth.models import UserRole
from app.modules.auth.schemas import Name, UserBase, UserResponse
from app.modules.vehicles.models import VehicleType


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
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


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


SpecialtyName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


class SpecialtyCreate(BaseModel):
    name: SpecialtyName


class SpecialtyUpdate(BaseModel):
    name: SpecialtyName | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_at_least_one_field(self):
        if self.name is None and self.is_active is None:
            raise ValueError("Provide at least one of: name, is_active")
        return self


class SpecialtyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_active: bool


BrandName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
VehicleModelName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


class BrandCreate(BaseModel):
    name: BrandName


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class VehicleModelCreate(BaseModel):
    name: VehicleModelName
    vehicle_type: VehicleType


class VehicleModelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    brand_id: int
    name: str
    vehicle_type: VehicleType


class UserNames(BaseModel):
    first_name: Name
    last_name: Name


class Decision(BaseModel):
    status: Literal["UPHELD", "DISMISSED"]
    note: str | None = Field(default=None, max_length=2000)
