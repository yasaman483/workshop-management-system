from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.admin.dependencies import require_admin
from app.modules.admin.schemas import AdminCreate, AdminProfile
from app.modules.auth import service as auth_service
from app.modules.auth.exceptions import PhoneAlreadyExistsError
from app.modules.auth.models import User
from app.modules.auth.schemas import UserResponse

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