from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.modules.auth import service
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.exceptions import (
    AccountDisabledError,
    AccountLockedError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    PhoneAlreadyExistsError,
)
from app.modules.auth.models import User
from app.modules.auth.schemas import TokenResponse, UserLogin, UserRegister, UserResponse
from app.core.config import settings
from app.db.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "refresh_token"
COOKIE_PATH = "/auth"  


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        path=COOKIE_PATH,
        httponly=True,
        secure=True,
        samesite="lax",
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserRegister, db: Session = Depends(get_db)):
    try:
        return service.register_user(db, data)
    except PhoneAlreadyExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, response: Response, db: Session = Depends(get_db)):
    try:
        pair = service.login(db, data.phone, data.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    except AccountDisabledError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))
    except AccountLockedError as exc:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc))

    _set_refresh_cookie(response, pair.refresh_token)
    return TokenResponse(access_token=pair.access_token)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if not refresh_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")
    try:
        pair = service.refresh(db, refresh_token)
    except InvalidRefreshTokenError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    except AccountDisabledError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=str(exc))

    _set_refresh_cookie(response, pair.refresh_token)
    return TokenResponse(access_token=pair.access_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if refresh_token:
        service.logout(db, refresh_token)

    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(
        key=REFRESH_COOKIE,
        path=COOKIE_PATH,
        httponly=True,
        secure=True,
        samesite="lax",
    )
    return response


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user

from . import account

router.include_router(account.router)


@router.post("/recovery/complete", response_model=TokenResponse)
def complete(data: account.Reset, response: Response, db: Session = Depends(get_db)):
    user, _ = account.challenge(db, data.phone, data.reset_token, True)
    if service.verify_password(data.new_password, user.password_hash):
        raise HTTPException(422, "Choose a different password")
    account.invalidate(db, user)
    user.password_hash = service.hash_password(data.new_password)
    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = service.utcnow()
    pair = service._issue_tokens(db, user)
    _set_refresh_cookie(response, pair.refresh_token)
    return TokenResponse(access_token=pair.access_token)
