import enum

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCDateTime
from app.modules.auth.models import BigIntPK


class AppointmentStatus(str, enum.Enum):
    BOOKED = "BOOKED"
    ATTENDED = "ATTENDED"
    CANCELLED = "CANCELLED"
    NO_SHOW = "NO_SHOW"


class Appointment(Base):
    __tablename__ = "appointment"

    __table_args__ = (
        ForeignKeyConstraint(
            ["vehicle_id", "customer_id"],
            ["vehicle.id", "vehicle.owner_id"],
            name="fk_appt_vehicle_owner",
        ),
        ForeignKeyConstraint(
            ["slot_id", "shop_id"],
            ["time_slot.id", "time_slot.shop_id"],
            name="fk_appt_slot_shop",
        ),
        CheckConstraint(
            "(status = 'CANCELLED') = (cancelled_at IS NOT NULL)",
            name="ck_appt_cancel_consistency",
        ),
        Index(
            "uq_appt_one_active_per_vehicle",
            "vehicle_id",
            unique=True,
            postgresql_where=text("status = 'BOOKED'"),
            sqlite_where=text("status = 'BOOKED'"),
        ),
        Index(
            "idx_appt_slot_booked",
            "slot_id",
            postgresql_where=text("status = 'BOOKED'"),
            sqlite_where=text("status = 'BOOKED'"),
        ),
        Index("idx_appt_shop_slot", "shop_id", "slot_id"),
        Index("idx_appt_customer", "customer_id", text("created_at DESC")),
        Index("idx_appt_vehicle", "vehicle_id", text("created_at DESC")),
        Index(
            "idx_appt_reminder_due",
            "slot_id",
            postgresql_where=text(
                "status = 'BOOKED' AND reminder_sent_at IS NULL"
            ),
            sqlite_where=text(
                "status = 'BOOKED' AND reminder_sent_at IS NULL"
            ),
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)

    customer_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=False,
    )
    vehicle_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)
    shop_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("workshop.id"),
        nullable=False,
    )
    slot_id: Mapped[int] = mapped_column(BigIntPK, nullable=False)

    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus, name="appointment_status"),
        nullable=False,
        default=AppointmentStatus.BOOKED,
        server_default=text("'BOOKED'"),
    )

    customer_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    shop_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    status_changed_at: Mapped[object] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )
    cancelled_at: Mapped[object | None] = mapped_column(
        UTCDateTime,
        nullable=True,
    )
    cancelled_by: Mapped[int | None] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=True,
    )
    cancel_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reminder_sent_at: Mapped[object | None] = mapped_column(
        UTCDateTime,
        nullable=True,
    )

    created_at: Mapped[object] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[object] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
