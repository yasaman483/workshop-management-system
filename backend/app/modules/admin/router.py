from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.admin import repository
from app.modules.admin import service as admin_service
from app.modules.admin.dependencies import require_admin
from app.modules.admin.exceptions import (
    AdminEditForbiddenError,
    BrandInUseError,
    BrandNameTakenError,
    BrandNotFoundError,
    CannotDeactivateFixedAdminError,
    CannotDeactivateSelfError,
    ModelInUseError,
    ModelNameTakenError,
    ModelNotFoundError,
    ReportAlreadyResolvedError,
    ReportNotFoundError,
    SpecialtyInUseError,
    SpecialtyNameTakenError,
    SpecialtyNotFoundError,
    UserNotFoundError,
    WorkshopNotFoundError,
)
from app.modules.admin.schemas import (
    AdminCreate,
    AdminProfile,
    AdminUserDetail,
    AdminWorkshop,
    BrandCreate,
    BrandOut,
    Decision,
    SpecialtyCreate,
    SpecialtyOut,
    SpecialtyUpdate,
    UserListResponse,
    UserNames,
    VehicleModelCreate,
    VehicleModelOut,
    WorkshopDeactivate,
)
from app.modules.auth import service as auth_service
from app.modules.auth.exceptions import PhoneAlreadyExistsError
from app.modules.auth.models import User, UserRole
from app.modules.auth.schemas import UserResponse
from app.modules.reviews.models import ReportStatus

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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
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
    except CannotDeactivateFixedAdminError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The built-in admin account cannot be deactivated",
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
        return admin_service.deactivate_workshop(db, workshop_id=workshop_id, reason=data.reason)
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
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specialty not found")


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
def update_specialty(specialty_id: int, data: SpecialtyUpdate, db: Session = Depends(get_db)):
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


def _brand_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle brand not found")


@router.post(
    "/vehicle-brands",
    response_model=BrandOut,
    status_code=status.HTTP_201_CREATED,
)
def create_brand(data: BrandCreate, db: Session = Depends(get_db)):
    try:
        return admin_service.create_brand(db, name=data.name)
    except BrandNameTakenError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A vehicle brand with this name already exists",
        ) from None


@router.delete("/vehicle-brands/{brand_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_brand(brand_id: int, db: Session = Depends(get_db)):
    try:
        admin_service.delete_brand(db, brand_id=brand_id)
    except BrandNotFoundError:
        raise _brand_not_found() from None
    except BrandInUseError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Brand still has models; delete its models first",
        ) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/vehicle-brands/{brand_id}/models",
    response_model=VehicleModelOut,
    status_code=status.HTTP_201_CREATED,
)
def create_vehicle_model(brand_id: int, data: VehicleModelCreate, db: Session = Depends(get_db)):
    try:
        return admin_service.create_vehicle_model(
            db, brand_id=brand_id, name=data.name, vehicle_type=data.vehicle_type
        )
    except BrandNotFoundError:
        raise _brand_not_found() from None
    except ModelNameTakenError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This brand already has a model with this name",
        ) from None


@router.delete("/vehicle-models/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle_model(model_id: int, db: Session = Depends(get_db)):
    try:
        admin_service.delete_vehicle_model(db, model_id=model_id)
    except ModelNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle model not found"
        ) from None
    except ModelInUseError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Model is used by one or more vehicles",
        ) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/workshops", response_model=list[AdminWorkshop])
def workshops(
    db: Session = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    return repository.list_workshops(db, offset, limit)


@router.patch("/users/{user_id}", response_model=UserResponse)
def edit_user(user_id: int, data: UserNames, db: Session = Depends(get_db)):
    try:
        return admin_service.edit_user_names(db, user_id, data.first_name, data.last_name)
    except UserNotFoundError as error:
        raise HTTPException(404, "User not found") from error
    except AdminEditForbiddenError as error:
        raise HTTPException(403, "Use administrator self-service") from error


@router.get("/review-reports")
def reports(
    state: ReportStatus | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return repository.list_review_reports(db, state, offset, limit)


@router.patch("/review-reports/{report_id}")
def resolve(
    report_id: int,
    data: Decision,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        return admin_service.resolve_report(
            db, report_id, admin.id, ReportStatus(data.status), data.note
        )
    except ReportNotFoundError as error:
        raise HTTPException(404, "Report not found") from error
    except ReportAlreadyResolvedError as error:
        raise HTTPException(409, "Report already resolved") from error
