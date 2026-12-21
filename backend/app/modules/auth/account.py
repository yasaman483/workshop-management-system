import hmac
import logging
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.modules.notifications import smsir

from . import service
from .dependencies import get_current_user
from .fixed_admin import get_fixed_admin_phone
from .models import Recovery, User
from .schemas import _DIGITS, Name, UserBase, UserResponse, _normalize_phone

router = APIRouter()

RECOVERY_TTL = timedelta(minutes=5)
RESEND_DELAY = timedelta(minutes=1)
MAX_RECOVERY_ATTEMPTS = 5


class Phone(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: str = Field(pattern=r"^09[0-9]{9}$")
    normalize = field_validator("phone", mode="before")(_normalize_phone)


class Verify(Phone):
    code: str = Field(pattern=r"^[0-9]{6}$")

    @field_validator("code", mode="before")
    @classmethod
    def digits(cls, value):
        return value.translate(_DIGITS) if isinstance(value, str) else value


class Reset(Phone):
    reset_token: str = Field(min_length=43, max_length=43, pattern="^[A-Za-z0-9_-]+$")
    new_password: str = Field(min_length=8, max_length=64)

    @field_validator("new_password")
    @classmethod
    def password(cls, value):
        return UserBase.validate_password(value)


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: Name | None = None
    last_name: Name | None = None
    phone: str | None = Field(default=None, pattern=r"^09[0-9]{9}$")
    current_password: str | None = None
    new_password: str | None = Field(default=None, min_length=8, max_length=64)
    normalize = field_validator("phone", mode="before")(_normalize_phone)

    @field_validator("new_password")
    @classmethod
    def password(cls, value):
        return UserBase.validate_password(value) if value is not None else None


def invalidate(db: Session, user: User) -> None:
    user.version += 1
    service.revoke_refresh_tokens(db, user.id)
    recovery = db.get(Recovery, user.id)
    if recovery:
        db.delete(recovery)


@router.patch("/me", response_model=UserResponse)
def edit(
    data: Profile,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.refresh(user, with_for_update=True)
    changes = data.model_dump(exclude_none=True, exclude={"current_password", "new_password"})
    if not changes and not data.new_password:
        raise HTTPException(422, "No changes supplied")
    if data.new_password or (data.phone and data.phone != user.phone):
        if not verify_password(data.current_password or "", user.password_hash):
            raise HTTPException(403, "Current password required")
        if data.phone and data.phone != user.phone and user.phone == get_fixed_admin_phone():
            raise HTTPException(409, "Fixed administrator phone is configured externally")
        if data.new_password:
            user.password_hash = hash_password(data.new_password)
        invalidate(db, user)
        response.delete_cookie("refresh_token", path="/auth")
    for key, value in changes.items():
        setattr(user, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Phone unavailable") from None
    return user


def digest(phone: str, value: str) -> str:
    return hmac.digest(
        settings.SECRET_KEY.encode(), f"reset:{phone}:{value}".encode(), "sha256"
    ).hex()


def lookup(db: Session, phone: str) -> User | None:
    return db.scalar(
        select(User).where(User.phone == phone, User.is_active.is_(True)).with_for_update()
    )


@router.post("/recovery/request", status_code=202)
def request_code(data: Phone, db: Session = Depends(get_db)):
    if not settings.SMS_ENABLED:
        raise HTTPException(503, "SMS is disabled")
    accepted = {"accepted": True}
    user = lookup(db, data.phone)
    if not user:
        return accepted
    row = db.get(Recovery, user.id)
    now = service.utcnow()
    if row and (
        now - row.sent < RESEND_DELAY
        or (row.expires > now and (row.attempts >= MAX_RECOVERY_ATTEMPTS or row.verified))
    ):
        return accepted
    code = f"{secrets.randbelow(1000000):06d}"
    row = row or Recovery(user_id=user.id)
    row.digest = digest(user.phone, code)
    row.sent = now
    row.expires = now + RECOVERY_TTL
    row.attempts = 0
    row.verified = False
    db.add(row)
    db.flush()
    minutes = str(int(RECOVERY_TTL.total_seconds() // 60)).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )
    try:
        smsir.send_sms(user.phone, f"کد بازیابی رمز عبور شما {code} است. اعتبار {minutes} دقیقه.")
    except smsir.SMSSendError as error:
        logging.getLogger(__name__).warning("Recovery SMS failed (%s)", error.code)
        row.attempts = MAX_RECOVERY_ATTEMPTS
    db.commit()
    return accepted


def challenge(db: Session, phone: str, value: str, verified: bool) -> tuple[User, Recovery]:
    user = lookup(db, phone)
    row = db.get(Recovery, user.id) if user else None
    error = HTTPException(400, "Invalid or expired recovery credential")
    if (
        not row
        or row.expires <= service.utcnow()
        or row.attempts >= MAX_RECOVERY_ATTEMPTS
        or row.verified != verified
    ):
        raise error
    if not hmac.compare_digest(row.digest, digest(phone, value)):
        row.attempts += 1
        db.commit()
        raise error
    return user, row


@router.post("/recovery/verify")
def verify(data: Verify, db: Session = Depends(get_db)):
    user, row = challenge(db, data.phone, data.code, False)
    token = secrets.token_urlsafe(32)
    row.digest = digest(user.phone, token)
    row.verified = True
    row.expires = service.utcnow() + RECOVERY_TTL
    db.commit()
    return {
        "must_change_password": True,
        "reset_token": token,
        "expires_in": int(RECOVERY_TTL.total_seconds()),
    }
