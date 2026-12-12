import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
    SmallInteger,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCDateTime
from app.modules.auth.models import BigIntPK


class NotificationType(str, enum.Enum):
    APPOINTMENT_BOOKED = "APPOINTMENT_BOOKED"
    APPOINTMENT_RESCHEDULED = "APPOINTMENT_RESCHEDULED"
    APPOINTMENT_CANCELLED = "APPOINTMENT_CANCELLED"
    APPOINTMENT_STATUS_CHANGED = "APPOINTMENT_STATUS_CHANGED"
    APPOINTMENT_REMINDER = "APPOINTMENT_REMINDER"
    SYSTEM = "SYSTEM"


class Notification(Base):
    __tablename__ = "notification"
    __table_args__ = (
        CheckConstraint(
            "is_read = (read_at IS NOT NULL)",
            name="ck_notification_read",
        ),
        Index(
            "idx_notification_user",
            "user_id",
            text("created_at DESC"),
        ),
        Index(
            "idx_notification_unread",
            "user_id",
            postgresql_where=text("NOT is_read"),
            sqlite_where=text("NOT is_read"),
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)

    user_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=False,
    )
    appointment_id: Mapped[int | None] = mapped_column(
        BigIntPK,
        ForeignKey("appointment.id"),
        nullable=True,
    )

    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, name="notification_type"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    read_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )

class SMSStatus(str, enum.Enum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


class SMSLog(Base):
    __tablename__ = "sms_log"
    __table_args__ = (
        CheckConstraint(
            "phone ~ '^09[0-9]{9}$'",
            name="ck_sms_phone",
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "(status = 'SENT') = (sent_at IS NOT NULL)",
            name="ck_sms_sent",
        ),
        Index(
            "idx_sms_queue",
            "next_attempt_at",
            postgresql_where=text("status = 'PENDING'"),
            sqlite_where=text("status = 'PENDING'"),
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)

    notification_id: Mapped[int | None] = mapped_column(
        BigIntPK,
        ForeignKey("notification.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[int | None] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=True,
    )
    phone: Mapped[str] = mapped_column(String(11), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[SMSStatus] = mapped_column(
        Enum(SMSStatus, name="sms_status"),
        nullable=False,
        default=SMSStatus.PENDING,
        server_default=text("'PENDING'"),
    )
    attempt_count: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    next_attempt_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )