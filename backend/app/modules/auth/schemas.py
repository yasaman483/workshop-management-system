import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.modules.auth.models import UserRole

## Persian and Arabic digits are converted to English.
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_PHONE_RE = re.compile(r"^09[0-9]{9}$")

def validate_name(value: str) -> str:
    if not any(c.isalpha() for c in value) or any(
        not c.isalpha() and c not in " -'’‌" and not ("ً" <= c <= "ْ") for c in value
    ):
        raise ValueError("Invalid name")
    return value


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60),
                 AfterValidator(validate_name)]


def _normalize_phone(value):
    if isinstance(value, str):
        return value.translate(_DIGITS).strip()
    return value


class UserBase(BaseModel):
    first_name: Name
    last_name: Name
    phone: str
    password: str = Field(min_length=8, max_length=64)

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value):
        return _normalize_phone(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not _PHONE_RE.match(value):
            raise ValueError("Invalid Iranian phone number")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("Password must contain at least one letter and one digit")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long")
        return value


class UserRegister(UserBase):
    role: UserRole = UserRole.CUSTOMER

    @field_validator("role")
    @classmethod
    def forbid_admin(cls, value: UserRole) -> UserRole:
        if value == UserRole.ADMIN:
            raise ValueError("Admin accounts cannot be self-registered")
        return value


class UserLogin(BaseModel):
    phone: str = Field(min_length=1)
    password: str = Field(min_length=1)

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value):
        return _normalize_phone(value)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: str
    role: UserRole
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"