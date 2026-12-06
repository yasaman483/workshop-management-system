from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth import service as auth_service
from app.modules.auth.exceptions import PhoneAlreadyExistsError
from app.modules.auth.models import User, UserRole
from app.modules.auth.schemas import UserResponse

from app.modules.admin import repository
from app.modules.admin import service as admin_service
from app.modules.admin.exceptions import (CannotDeactivateSelfError, UserNotFoundError, WorkshopNotFoundError, SpecialtyInUseError,SpecialtyNameTakenError, SpecialtyNotFoundError)
from app.modules.admin.dependencies import require_admin
from app.modules.admin.schemas import (AdminCreate, AdminProfile, AdminUserDetail, UserListResponse, AdminWorkshop, WorkshopDeactivate, SpecialtyCreate, SpecialtyOut, SpecialtyUpdate)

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

def _specialty_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Specialty not found"
    )


def _specialty_name_taken() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="A specialty with this name already exists",
    )


@router.get("/specialties", response_model=list[SpecialtyOut])
def read_specialties(is_active: bool | None = None, db: Session = Depends(get_db)):
    return admin_service.list_specialties(db, is_active=is_active)


@router.post(
    "/specialties",
    response_model=SpecialtyOut,
    status_code=status.HTTP_201_CREATED,
)
def create_specialty(data: SpecialtyCreate, db: Session = Depends(get_db)):
    try:
        return admin_service.create_specialty(db, name=data.name)
    except SpecialtyNameTakenError:
        raise _specialty_name_taken() from None


@router.patch("/specialties/{specialty_id}", response_model=SpecialtyOut)
def update_specialty(
    specialty_id: int, data: SpecialtyUpdate, db: Session = Depends(get_db)
):
    try:
        return admin_service.update_specialty(
            db, specialty_id=specialty_id, name=data.name, is_active=data.is_active
        )
    except SpecialtyNotFoundError:
        raise _specialty_not_found() from None
    except SpecialtyNameTakenError:
        raise _specialty_name_taken() from None


@router.delete("/specialties/{specialty_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_specialty(specialty_id: int, db: Session = Depends(get_db)):
    try:
        admin_service.delete_specialty(db, specialty_id=specialty_id)
    except SpecialtyNotFoundError:
        raise _specialty_not_found() from None
    except SpecialtyInUseError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Specialty is used by one or more workshops; deactivate it instead",
        ) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)