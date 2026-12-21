from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.modules.auth.exceptions import (
    AccountDisabledError,
    AccountLockedError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    PhoneAlreadyExistsError,
    RefreshTokenReuseError,
)
from app.modules.auth.models import RefreshToken, User, UserRole
from app.modules.auth.schemas import UserBase, UserRegister

_DUMMY_HASH = hash_password("dummy-password-1")


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------- register ----------


def _create_user(db: Session, data: UserBase, role: UserRole) -> User:
    if db.scalar(select(User).where(User.phone == data.phone)):
        raise PhoneAlreadyExistsError()

    user = User(
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        password_hash=hash_password(data.password),
        role=role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise PhoneAlreadyExistsError() from None
    db.refresh(user)
    return user


def register_user(db: Session, data: UserRegister) -> User:
    return _create_user(db, data, data.role)


def create_admin(db: Session, data: UserBase) -> User:
    return _create_user(db, data, UserRole.ADMIN)


# ---------- login ----------


def _issue_tokens(db: Session, user: User) -> TokenPair:
    access = create_access_token(user.id, user.role.value, version=user.version)
    refresh, jti = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            jti=jti,
            user_id=user.id,
            expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()
    return TokenPair(access_token=access, refresh_token=refresh)


def login(db: Session, phone: str, password: str) -> TokenPair:
    user = db.scalar(select(User).where(User.phone == phone).with_for_update())
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise InvalidCredentialsError()

    now = utcnow()
    if user.locked_until is not None:
        if user.locked_until > now:
            raise AccountLockedError()
        user.locked_until = None
        user.failed_login_count = 0

    if not verify_password(password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.MAX_FAILED_LOGINS:
            user.locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
        db.commit()
        raise InvalidCredentialsError()

    if not user.is_active:
        raise AccountDisabledError()

    return finish_login(db, user, now)


def finish_login(db: Session, user: User, now: datetime) -> TokenPair:
    """Commit a successful login or password reset with its new session."""
    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now
    return _issue_tokens(db, user)


# ---------- refresh ----------


def revoke_refresh_tokens(db: Session, user_id: int) -> None:
    """Stage revocation in the caller's transaction, without committing other changes."""
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


def refresh(db: Session, refresh_token: str) -> TokenPair:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except TokenError:
        raise InvalidRefreshTokenError() from None

    # Match the user -> refresh row lock order used when changing credentials.
    try:
        uid = int(payload["sub"])
    except (ValueError, KeyError, TypeError):
        raise InvalidRefreshTokenError() from None
    user = db.get(User, uid, with_for_update=True)
    # Row-level locking; prevents two simultaneous refreshes using the same token (on PostgreSQL)
    row = db.scalar(
        select(RefreshToken).where(RefreshToken.jti == payload["jti"]).with_for_update()
    )
    if row is None:
        raise InvalidRefreshTokenError()

    if row.revoked_at is not None:
        revoke_refresh_tokens(db, row.user_id)
        db.commit()
        raise RefreshTokenReuseError()

    if user is None or row.user_id != uid:
        raise InvalidRefreshTokenError()
    if not user.is_active:
        raise AccountDisabledError()

    row.revoked_at = utcnow()  # rotation: old token will be revoke
    return _issue_tokens(db, user)


# ----------  logout ----------


def logout(db: Session, refresh_token: str) -> None:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except TokenError:
        return  # logout must always be successfull

    row = db.scalar(select(RefreshToken).where(RefreshToken.jti == payload["jti"]))
    if row is not None and row.revoked_at is None:
        row.revoked_at = utcnow()
        db.commit()
