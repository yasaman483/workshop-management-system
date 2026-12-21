from datetime import datetime, date 
import enum
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    Enum as SAEnum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime
from app.modules.auth.models import BigIntPK, User


class Province(Base):
    """Represent an administrative province containing cities."""

    __tablename__ = 'province'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    cities: Mapped[list['City']] = relationship(
        back_populates='province',
        order_by='City.id',
    )


class City(Base):
    """Represent a city belonging to a province."""

    __tablename__ = 'city'
    __table_args__ = (
        UniqueConstraint('province_id', 'name', name='uq_city_province_name'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    province_id: Mapped[int] = mapped_column(ForeignKey('province.id'))
    name: Mapped[str] = mapped_column(String(60))
    province: Mapped[Province] = relationship(back_populates='cities')


class Specialty(Base):

    __tablename__ = 'specialty'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Workshop(Base):

    __tablename__ = 'workshop'
    __table_args__ = (
        CheckConstraint('latitude BETWEEN -90 AND 90', name='ck_shop_lat'),
        CheckConstraint('longitude BETWEEN -180 AND 180', name='ck_shop_lng'),
        CheckConstraint('change_deadline_hours >= 0', name='ck_shop_deadline'),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    manager_id: Mapped[int] = mapped_column(BigIntPK, ForeignKey('user_account.id'), index=True)
    manager: Mapped[User] = relationship()
    name: Mapped[str] = mapped_column(String(150))
    phone: Mapped[str] = mapped_column(String(11))
    city_id: Mapped[int] = mapped_column(ForeignKey('city.id'))
    city: Mapped[City] = relationship()
    address: Mapped[str] = mapped_column(Text)
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_deadline_hours: Mapped[int] = mapped_column(SmallInteger, default=12)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    deactivated_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    deactivation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, server_default=func.now(), onupdate=func.now()
    )

    images: Mapped[list['WorkshopImage']] = relationship(
        back_populates='shop',
        order_by='WorkshopImage.sort_order, WorkshopImage.id',
        cascade='all, delete-orphan',
    )
    specialty_links: Mapped[list['WorkshopSpecialty']] = relationship(
        back_populates='shop',
        order_by='WorkshopSpecialty.specialty_id',
        cascade='all, delete-orphan',
    )
    working_days: Mapped[list['WorkshopWorkingDay']] = relationship(
        back_populates='shop',
        order_by='WorkshopWorkingDay.weekday',
        cascade='all, delete-orphan',
    )
    slot_templates: Mapped[list['WorkshopSlotTemplate']] = relationship(
        back_populates='shop',
        order_by='WorkshopSlotTemplate.weekday, WorkshopSlotTemplate.start_time',
        cascade='all, delete-orphan',
    )

    @property
    def specialty_ids(self) -> list[int]:
        return [link.specialty_id for link in self.specialty_links]

    @property
    def owner(self) -> User:
        return self.manager


class WorkshopImage(Base):

    __tablename__ = 'workshop_image'
    __table_args__ = (
        Index(
            'uq_shop_cover_image',
            'shop_id',
            unique=True,
            postgresql_where=text('is_cover'),
            sqlite_where=text('is_cover'),
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        BigIntPK, ForeignKey('workshop.id', ondelete='CASCADE'), index=True
    )
    shop: Mapped[Workshop] = relationship(back_populates='images')
    file_path: Mapped[str] = mapped_column(String(500))
    is_cover: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(SmallInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, server_default=func.now())

    @property
    def url(self) -> str:
        return f'/workshops/{self.shop_id}/images/{self.id}/content'


class WorkshopSpecialty(Base):

    __tablename__ = 'workshop_specialty'

    shop_id: Mapped[int] = mapped_column(
        BigIntPK, ForeignKey('workshop.id', ondelete='CASCADE'), primary_key=True
    )
    specialty_id: Mapped[int] = mapped_column(ForeignKey('specialty.id'), primary_key=True)
    shop: Mapped[Workshop] = relationship(back_populates='specialty_links')
    specialty: Mapped[Specialty] = relationship()


class WorkshopWorkingDay(Base):

    __tablename__ = 'workshop_working_day'
    __table_args__ = (
        CheckConstraint('weekday BETWEEN 0 AND 6', name='ck_working_weekday'),
        CheckConstraint('close_time > open_time', name='ck_working_hours'),
    )

    shop_id: Mapped[int] = mapped_column(
        BigIntPK, ForeignKey('workshop.id', ondelete='CASCADE'), primary_key=True
    )
    weekday: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    open_time: Mapped[datetime.time] = mapped_column(Time)
    close_time: Mapped[datetime.time] = mapped_column(Time)
    shop: Mapped[Workshop] = relationship(back_populates='working_days')
    slot_templates: Mapped[list['WorkshopSlotTemplate']] = relationship(
        back_populates='working_day',
        cascade='all, delete-orphan',
        foreign_keys='[WorkshopSlotTemplate.shop_id, WorkshopSlotTemplate.weekday]',
        viewonly=True,
        order_by='WorkshopSlotTemplate.start_time',
    )


class WorkshopSlotTemplate(Base):

    __tablename__ = 'workshop_slot_template'
    __table_args__ = (
        ForeignKeyConstraint(
            ['shop_id', 'weekday'],
            ['workshop_working_day.shop_id', 'workshop_working_day.weekday'],
            name='fk_template_working_day',
        ),
        CheckConstraint('capacity > 0', name='ck_template_capacity'),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        BigIntPK, ForeignKey('workshop.id', ondelete='CASCADE'), index=True
    )
    weekday: Mapped[int] = mapped_column(SmallInteger)
    start_time: Mapped[datetime.time] = mapped_column(Time)
    end_time: Mapped[datetime.time] = mapped_column(Time)
    capacity: Mapped[int] = mapped_column(SmallInteger)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    shop: Mapped[Workshop] = relationship(back_populates='slot_templates')
    working_day: Mapped[WorkshopWorkingDay] = relationship(
        back_populates='slot_templates',
        foreign_keys='[WorkshopSlotTemplate.shop_id, WorkshopSlotTemplate.weekday]',
        viewonly=True,
    )


class SlotStatus(str, enum.Enum):
    """Represent whether a generated calendar slot can accept bookings."""

    OPEN = 'OPEN'
    BLOCKED = 'BLOCKED'


class WorkshopHoliday(Base):
    """Represent a date when a workshop is closed."""

    __tablename__ = 'workshop_holiday'
    __table_args__ = (
        UniqueConstraint('shop_id', 'holiday_date', name='uq_holiday'),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        BigIntPK,
        ForeignKey('workshop.id', ondelete='CASCADE'),
    )
    holiday_date: Mapped[date] = mapped_column(Date)
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)


class TimeSlot(Base):
    """Represent a dated appointment slot generated from a weekly template."""

    __tablename__ = 'time_slot'
    __table_args__ = (
        UniqueConstraint('id', 'shop_id', name='uq_slot_id_shop'),
        UniqueConstraint(
            'shop_id',
            'slot_date',
            'start_time',
            name='uq_slot_shop_start',
        ),
        CheckConstraint(
            "end_time > start_time AND end_time - start_time <= INTERVAL '4 hours'",
            name='ck_slot_4h',
        ),
        CheckConstraint('capacity > 0', name='ck_slot_capacity'),
        CheckConstraint(
            "status = 'BLOCKED' OR blocked_reason IS NULL",
            name='ck_slot_blocked_reason',
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    shop_id: Mapped[int] = mapped_column(BigIntPK, ForeignKey('workshop.id'))
    template_id: Mapped[int | None] = mapped_column(
        BigIntPK,
        ForeignKey('workshop_slot_template.id', ondelete='SET NULL'),
        nullable=True,
    )
    slot_date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[datetime.time] = mapped_column(Time)
    end_time: Mapped[datetime.time] = mapped_column(Time)
    capacity: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[SlotStatus] = mapped_column(
        SAEnum(SlotStatus, name='slot_status'),
        default=SlotStatus.OPEN,
    )
    blocked_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        server_default=func.now(),
    )
