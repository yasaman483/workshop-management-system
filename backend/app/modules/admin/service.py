from sqlalchemy import update
from sqlalchemy.orm import Session

from app.modules.admin.exceptions import CannotDeactivateSelfError, UserNotFoundError
from app.modules.auth.models import RefreshToken, User
from app.modules.auth.service import utcnow


def _get_user_or_raise(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFoundError()
    return user


def deactivate_user(db: Session, *, actor: User, user_id: int) -> User:
    user = _get_user_or_raise(db, user_id)
    if user.id == actor.id:
        raise CannotDeactivateSelfError()

    user.is_active = False
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    db.commit()
    db.refresh(user)
    return user


def activate_user(db: Session, *, user_id: int) -> User:
    user = _get_user_or_raise(db, user_id)
    user.is_active = True
    db.commit()
    db.refresh(user)
    return user