import logging

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.modules.auth import service
from app.modules.auth.exceptions import PhoneAlreadyExistsError
from app.modules.auth.models import User, UserRole
from app.modules.auth.schemas import UserBase, _normalize_phone

logger = logging.getLogger(__name__)

CREATED = "created"
ALREADY_EXISTS = "already_exists"

_SETTING_NAMES = {
    "first_name": "ADMIN_FIRST_NAME",
    "last_name": "ADMIN_LAST_NAME",
    "phone": "ADMIN_PHONE",
    "password": "ADMIN_PASSWORD",
}


class FixedAdminError(Exception):
    """The fixed admin account cannot be created from the current configuration."""


def get_fixed_admin_phone(cfg=settings) -> str | None:
    """Return the normalized phone of the fixed admin, or None if not configured."""
    if not cfg.ADMIN_PHONE:
        return None
    return _normalize_phone(cfg.ADMIN_PHONE)


def run(db, *, phone, password, first_name, last_name) -> str:
    data = UserBase(
        first_name=first_name, last_name=last_name, phone=phone, password=password
    )

    existing = db.scalar(select(User).where(User.phone == data.phone))
    if existing is None:
        try:
            service.create_admin(db, data)
        except PhoneAlreadyExistsError:
            # Another process created it between our check and our insert.
            return ALREADY_EXISTS
        return CREATED
    if existing.role == UserRole.ADMIN:
        return ALREADY_EXISTS
    raise FixedAdminError(
        "ADMIN_PHONE belongs to a non-admin account; refusing to change its role"
    )


def ensure_fixed_admin(session_factory, cfg=settings) -> str | None:
    phone, password = cfg.ADMIN_PHONE, cfg.ADMIN_PASSWORD

    if not phone and not password:
        return None
    if not phone or not password:
        raise FixedAdminError("ADMIN_PHONE and ADMIN_PASSWORD must be set together")

    try:
        with session_factory() as db:
            return run(
                db,
                phone=phone,
                password=password,
                first_name=cfg.ADMIN_FIRST_NAME,
                last_name=cfg.ADMIN_LAST_NAME,
            )
    except ValidationError as exc:
        # Report only which setting is wrong, never the submitted value.
        problems = "; ".join(
            f"Invalid {_SETTING_NAMES.get(str(error['loc'][0]), error['loc'][0])}: "
            f"{error['msg']}"
            for error in exc.errors()
        )
        raise FixedAdminError(problems) from None
    except SQLAlchemyError:
        logger.exception("Could not create or verify the fixed admin account")
        return None