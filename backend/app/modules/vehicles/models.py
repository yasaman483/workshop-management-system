import enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Computed,
    Enum,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime

if TYPE_CHECKING:
    from app.modules.auth.models import User


BigIntPK = BigInteger().with_variant(Integer, "sqlite")


class VehicleType(str, enum.Enum):
    CAR = "CAR"
    SUV = "SUV"
    PICKUP = "PICKUP"
    VAN = "VAN"
    MOTORCYCLE = "MOTORCYCLE"
    TRUCK = "TRUCK"


class VehicleBrand(Base):
    __tablename__ = "vehicle_brand"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)

    models: Mapped[list["VehicleModel"]] = relationship(back_populates="brand")


class VehicleModel(Base):
    __tablename__ = "vehicle_model"

    __table_args__ = (
        UniqueConstraint(
            "brand_id",
            "name",
            name="uq_model_brand_name",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    brand_id: Mapped[int] = mapped_column(
        ForeignKey("vehicle_brand.id"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    vehicle_type: Mapped[VehicleType] = mapped_column(
        Enum(VehicleType, name="vehicle_type"),
        nullable=False,
    )

    brand: Mapped["VehicleBrand"] = relationship(back_populates="models")
    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="model")


class Vehicle(Base):
    __tablename__ = "vehicle"

    __table_args__ = (
        UniqueConstraint(
            "id",
            "owner_id",
            name="uq_vehicle_id_owner",
        ),
        CheckConstraint(
            "plate_left ~ '^[0-9]{2}$'",
            name="ck_plate_left",
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "plate_serial ~ '^[0-9]{3}$'",
            name="ck_plate_serial",
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "plate_region ~ '^[0-9]{2}$'",
            name="ck_plate_region",
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "plate_letter IN "
            "('الف', 'ب', 'پ', 'ت', 'ث', 'ج', 'چ', 'د', 'ز', 'س', "
            "'ش', 'ص', 'ط', 'ع', 'ف', 'ق', 'ک', 'گ', 'ل', 'م', "
            "'ن', 'و', 'ه', 'ی')",
            name="ck_plate_letter",
        ).ddl_if(dialect="postgresql"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, Identity(always=True), primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey("user_account.id"),
        nullable=False,
    )
    model_id: Mapped[int] = mapped_column(
        ForeignKey("vehicle_model.id"),
        nullable=False,
    )

    plate_left: Mapped[str] = mapped_column(String(2), nullable=False)
    plate_letter: Mapped[str] = mapped_column(String(3), nullable=False)
    plate_serial: Mapped[str] = mapped_column(String(3), nullable=False)
    plate_region: Mapped[str] = mapped_column(String(2), nullable=False)

    plate_number: Mapped[str] = mapped_column(
        Text,
        Computed(
            "plate_left || plate_letter || plate_serial || '-' || plate_region",
            persisted=True,
        ),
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
    deleted_at: Mapped[object | None] = mapped_column(
        UTCDateTime,
        nullable=True,
    )

    owner: Mapped["User"] = relationship("User")
    model: Mapped["VehicleModel"] = relationship(back_populates="vehicles")


Index(
    "uq_vehicle_plate_active",
    Vehicle.plate_number,
    unique=True,
    postgresql_where=text("deleted_at IS NULL"),
    sqlite_where=text("deleted_at IS NULL"),
)

Index(
    "idx_vehicle_owner",
    Vehicle.owner_id,
    postgresql_where=text("deleted_at IS NULL"),
    sqlite_where=text("deleted_at IS NULL"),
)
