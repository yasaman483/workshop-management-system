import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCDateTime
from app.modules.auth.models import BigIntPK


class ReviewTarget(str, enum.Enum):
    SHOP = "SHOP"
    CUSTOMER = "CUSTOMER"


class ReportStatus(str, enum.Enum):
    PENDING = "PENDING"
    UPHELD = "UPHELD"
    DISMISSED = "DISMISSED"


class Review(Base):
    __tablename__ = "review"
    __table_args__ = (
        UniqueConstraint(
            "appointment_id",
            "reviewer_id",
            "target_type",
            name="uq_review_once",
        ),
        CheckConstraint(
            "rating BETWEEN 1 AND 5",
            name="ck_review_rating",
        ),
        Index(
            "idx_review_appointment",
            "appointment_id",
            "target_type",
            postgresql_where=text("NOT is_hidden"),
            sqlite_where=text("NOT is_hidden"),
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    appointment_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("appointment.id"),
        nullable=False,
    )
    reviewer_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=False,
    )
    target_type: Mapped[ReviewTarget] = mapped_column(
        Enum(ReviewTarget, name="review_target"),
        nullable=False,
    )
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_hidden: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )


class ReviewReport(Base):
    __tablename__ = "review_report"
    __table_args__ = (
        UniqueConstraint(
            "review_id",
            "reporter_id",
            name="uq_report_once",
        ),
        CheckConstraint(
            "(status = 'PENDING' AND resolved_at IS NULL AND resolved_by IS NULL) "
            "OR (status <> 'PENDING' AND resolved_at IS NOT NULL AND resolved_by IS NOT NULL)",
            name="ck_report_resolution",
        ),
        Index(
            "idx_report_pending",
            "created_at",
            postgresql_where=text("status = 'PENDING'"),
            sqlite_where=text("status = 'PENDING'"),
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    review_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("review.id", ondelete="CASCADE"),
        nullable=False,
    )
    reporter_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, name="report_status"),
        nullable=False,
        default=ReportStatus.PENDING,
        server_default=text("'PENDING'"),
    )
    resolved_by: Mapped[int | None] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=True,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime,
        nullable=True,
    )
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        server_default=func.now(),
    )
