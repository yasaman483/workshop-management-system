from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user, require_role
from app.modules.auth.models import User, UserRole
from app.modules.vehicles import service
from app.modules.vehicles.schemas import (
    VehicleAppointmentHistoryResponse,
    VehicleBrandResponse,
    VehicleCreate,
    VehicleModelResponse,
    VehicleResponse,
    VehicleUpdate,
)

router = APIRouter(tags=["vehicles"])


def _handle_service_error(exc: Exception) -> HTTPException:
    if isinstance(exc, service.VehicleNotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found",
        )

    if isinstance(exc, service.VehicleModelNotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle model not found",
        )

    if isinstance(exc, service.VehicleBrandNotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle brand not found",
        )

    if isinstance(exc, service.DuplicateVehiclePlateError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active vehicle with this plate already exists",
        )

    raise exc


@router.get(
    "/vehicles",
    response_model=list[VehicleResponse],
)
def list_vehicles(
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    return service.list_vehicles(db, user.id)


@router.post(
    "/vehicles",
    response_model=VehicleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_vehicle(
    data: VehicleCreate,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    try:
        return service.create_vehicle(db, user.id, data)
    except (
        service.VehicleModelNotFoundError,
        service.DuplicateVehiclePlateError,
    ) as exc:
        raise _handle_service_error(exc) from exc


@router.get(
    "/vehicles/{vehicle_id}",
    response_model=VehicleResponse,
)
def get_vehicle(
    vehicle_id: int,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    try:
        return service.get_vehicle(db, vehicle_id, user.id)
    except service.VehicleNotFoundError as exc:
        raise _handle_service_error(exc) from exc


@router.get(
    "/vehicles/{vehicle_id}/appointment-history",
    response_model=list[VehicleAppointmentHistoryResponse],
)
def get_vehicle_appointment_history(
    vehicle_id: int,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    """Retrieve the authenticated customer's appointment history for a vehicle."""
    try:
        return service.get_vehicle_appointment_history(
            db,
            vehicle_id,
            user.id,
        )
    except service.VehicleNotFoundError as exc:
        raise _handle_service_error(exc) from exc


@router.patch(
    "/vehicles/{vehicle_id}",
    response_model=VehicleResponse,
)
def update_vehicle(
    vehicle_id: int,
    data: VehicleUpdate,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    try:
        return service.update_vehicle(db, vehicle_id, user.id, data)
    except (
        service.VehicleNotFoundError,
        service.VehicleModelNotFoundError,
        service.DuplicateVehiclePlateError,
    ) as exc:
        raise _handle_service_error(exc) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.delete(
    "/vehicles/{vehicle_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_vehicle(
    vehicle_id: int,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    try:
        service.delete_vehicle(db, vehicle_id, user.id)
    except service.VehicleNotFoundError as exc:
        raise _handle_service_error(exc) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/vehicle-brands",
    response_model=list[VehicleBrandResponse],
)
def list_vehicle_brands(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.list_vehicle_brands(db)


@router.get(
    "/vehicle-brands/{brand_id}/models",
    response_model=list[VehicleModelResponse],
)
def list_vehicle_models(
    brand_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return service.list_vehicle_models(db, brand_id)
    except service.VehicleBrandNotFoundError as exc:
        raise _handle_service_error(exc) from exc
