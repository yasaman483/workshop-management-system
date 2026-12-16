from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from app.modules.notifications.sms_worker import process_sms_queue
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.auth.dependencies import require_role
from app.modules.auth.models import User, UserRole
from app.modules.bookings import service
from app.modules.bookings.schemas import (
    AppointmentCancel,
    AppointmentCreate,
    AppointmentResponse,
    AppointmentReschedule,
)


router = APIRouter(tags=["appointments"])


def _handle_service_error(exc: Exception) -> HTTPException:
    if isinstance(exc, service.VehicleNotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found",
        )

    if isinstance(exc, service.SlotNotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Slot not found",
        )

    if isinstance(exc, service.SlotUnavailableError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Slot is not available",
        )

    if isinstance(exc, service.WorkshopUnavailableError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Workshop is not available",
        )

    if isinstance(exc, service.SlotFullError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Slot is full",
        )

    if isinstance(exc, service.ActiveAppointmentExistsError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vehicle already has an active appointment",
        )

    raise exc


@router.post(
    "/appointments",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_appointment(
    payload: AppointmentCreate,
    background_tasks: BackgroundTasks,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    """
    Create a new appointment for the authenticated customer.

    The customer must own an active vehicle and select an available
    slot belonging to an active workshop.

    Args:
        payload: Vehicle ID, slot ID, and optional customer note.
        user: Authenticated customer.
        db: Database session.

    Returns:
        The newly created appointment.

    Raises:
        HTTPException 404: Vehicle or slot does not exist.
        HTTPException 409: Workshop or slot is unavailable, the slot is full,
            or the vehicle already has an active appointment.
    """
    try:
        appointment = service.create_appointment(
            db=db,
            customer_id=user.id,
            vehicle_id=payload.vehicle_id,
            slot_id=payload.slot_id,
            customer_note=payload.customer_note,
        )
        background_tasks.add_task(process_sms_queue, appointment.id)
        return appointment
    except (
        service.VehicleNotFoundError,
        service.SlotNotFoundError,
        service.SlotUnavailableError,
        service.WorkshopUnavailableError,
        service.SlotFullError,
        service.ActiveAppointmentExistsError,
    ) as exc:
        raise _handle_service_error(exc) from exc

@router.get(
    "/appointments",
    response_model=list[AppointmentResponse],
)
def list_appointments(
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    """
    Retrieve all appointments belonging to the authenticated customer.

    Args:
        user: Authenticated customer.
        db: Database session.

    Returns:
        A list of the customer's appointments.
    """
    return service.list_customer_appointments(
        db=db,
        customer_id=user.id,
    )

@router.get(
    "/appointments/{appointment_id}",
    response_model=AppointmentResponse,
)
def get_appointment(
    appointment_id: int,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    """
    Retrieve an appointment owned by the authenticated customer.

    Args:
        appointment_id: ID of the appointment to retrieve.
        user: Authenticated customer.
        db: Database session.

    Returns:
        The requested appointment.

    Raises:
        HTTPException 404: The appointment does not exist or is not owned
            by the authenticated customer.
    """
    appointment = service.get_customer_appointment(
        db=db,
        customer_id=user.id,
        appointment_id=appointment_id,
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        )

    return appointment

@router.post(
    "/appointments/{appointment_id}/cancel",
    response_model=AppointmentResponse,
)
def cancel_appointment(
    appointment_id: int,
    payload: AppointmentCancel,
    background_tasks: BackgroundTasks,
    user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    """
    Cancel an appointment belonging to the authenticated customer.

    Args:
        appointment_id: ID of the appointment to cancel.
        payload: Cancellation reason.
        user: Authenticated customer.
        db: Database session.

    Returns:
        The updated appointment with CANCELLED status.

    Raises:
        HTTPException 404: The appointment does not exist or is not owned
            by the authenticated customer.
        HTTPException 409: The appointment cannot be cancelled.
    """
    try:
        appointment = service.cancel_appointment(
            db=db,
            customer_id=user.id,
            appointment_id=appointment_id,
            cancel_reason=payload.cancel_reason,
        )
        background_tasks.add_task(process_sms_queue, appointment.id)
        return appointment
    except service.AppointmentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        ) from exc
    except service.AppointmentNotCancellableError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Appointment cannot be cancelled",
        ) from exc
@router.post(
    "/appointments/{appointment_id}/reschedule",
    response_model=AppointmentResponse,
)
def reschedule_appointment(
    appointment_id: int,
    payload: AppointmentReschedule,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    """
    Reschedule an appointment to another available slot.

    Args:
        appointment_id: ID of the appointment to reschedule.
        payload: ID of the new slot.
        current_user: Authenticated customer.
        db: Database session.

    Returns:
        The updated appointment.

    Raises:
        HTTPException 404: The appointment or requested slot does not exist.
        HTTPException 409: The appointment cannot be rescheduled, the slot
            is unavailable, or the slot is full.
    """
    try:
        appointment = service.reschedule_appointment(
            db=db,
            customer_id=current_user.id,
            appointment_id=appointment_id,
            new_slot_id=payload.new_slot_id,
        )
        background_tasks.add_task(process_sms_queue, appointment.id)
        return appointment
    except service.AppointmentNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found",
        )
    except service.AppointmentNotReschedulableError:
        raise HTTPException(
            status_code=409,
            detail="Appointment cannot be rescheduled",
        )
    except service.SlotNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Slot not found",
        )
    except service.SlotUnavailableError:
        raise HTTPException(
            status_code=409,
            detail="Slot is not available",
        )
    except service.SlotFullError:
        raise HTTPException(
            status_code=409,
            detail="Slot is full",
        )
