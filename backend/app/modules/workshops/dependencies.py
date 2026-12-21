"""Shared manager checks for all workshop routes."""

from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import require_role
from app.modules.auth.models import User, UserRole

from .models import Workshop

DB = Annotated[Session, Depends(get_db)]
Manager = Annotated[User, Depends(require_role(UserRole.SHOP_MANAGER))]


def owned(workshop_id: int, manager: Manager, db: DB) -> Workshop:
    shop = db.scalar(
        select(Workshop)
        .where(Workshop.id == workshop_id, Workshop.manager_id == manager.id)
        .with_for_update()
    )
    if shop is None:
        raise HTTPException(404, 'Workshop not found')
    return shop


Owned = Annotated[Workshop, Depends(owned)]
