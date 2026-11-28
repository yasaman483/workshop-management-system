from fastapi import APIRouter, Depends

from app.modules.admin.dependencies import require_admin
from app.modules.admin.schemas import AdminProfile
from app.modules.auth.models import User

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/me", response_model=AdminProfile)
def read_current_admin(admin: User = Depends(require_admin)):
    return admin