"""Single-slot occupancy. Callers changing capacity or bookings lock the slot first."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Appointment, AppointmentStatus


def booked_count(db: Session, slot_id: int) -> int:
    return db.execute(
        select(func.count(Appointment.id)).where(
            Appointment.slot_id == slot_id,
            Appointment.status == AppointmentStatus.BOOKED,
        )
    ).scalar_one()
