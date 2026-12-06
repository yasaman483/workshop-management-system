from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth import service as auth_service
from app.modules.auth.exceptions import PhoneAlreadyExistsError
from app.modules.auth.models import User, UserRole
from app.modules.auth.schemas import UserResponse

from app.modules.admin import repository
from app.modules.admin import service as admin_service
from app.modules.admin.exceptions import CannotDeactivateSelfError, UserNotFoundError, WorkshopNotFoundError
from app.modules.admin.dependencies import require_admin
from app.modules.admin.schemas import (AdminCreate, AdminProfile, AdminUserDetail, UserListResponse, AdminWorkshop, WorkshopDeactivate)

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/me", response_model=AdminProfile)
def read_current_admin(admin: User = Depends(require_admin)):
    return admin


@router.post(
    "/admins",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin(data: AdminCreate, db: Session = Depends(get_db)):
    try:
        return auth_service.create_admin(db, data)
    except PhoneAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Phone number is already registered",
        ) from None


@router.get("/users", response_model=UserListResponse)
def read_users(
    role: UserRole | None = None,
    is_active: bool | None = None,
    search: str | None = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = repository.list_users(
        db,
        role=role,
        is_active=is_active,
        search=search,
        page=page,
        page_size=page_size,
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/users/{user_id}", response_model=AdminUserDetail)
def read_user(user_id: int, db: Session = Depends(get_db)):
    user = repository.get_user(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return user


@router.post("/users/{user_id}/deactivate", response_model=AdminUserDetail)
def deactivate_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        return admin_service.deactivate_user(db, actor=admin, user_id=user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        ) from None
    except CannotDeactivateSelfError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Admins cannot deactivate their own account",
        ) from None


@router.post("/users/{user_id}/activate", response_model=AdminUserDetail)
def activate_user(user_id: int, db: Session = Depends(get_db)):
    try:
        return admin_service.activate_user(db, user_id=user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        ) from None


@router.post("/workshops/{workshop_id}/deactivate", response_model=AdminWorkshop)
def deactivate_workshop(
    workshop_id: int,
    data: WorkshopDeactivate,
    db: Session = Depends(get_db),
):
    try:
        return admin_service.deactivate_workshop(
            db, workshop_id=workshop_id, reason=data.reason
        )
    except WorkshopNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Workshop not found"
        ) from None


@router.post("/workshops/{workshop_id}/activate", response_model=AdminWorkshop)
def activate_workshop(workshop_id: int, db: Session = Depends(get_db)):
    try:
        return admin_service.activate_workshop(db, workshop_id=workshop_id)
    except WorkshopNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Workshop not found"
        ) from None