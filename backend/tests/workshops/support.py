"""ORM builders shared by the workshop suggestion tests (SQLite-friendly)."""
import itertools
from datetime import date, datetime, time, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.modules.auth.models import User, UserRole
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.vehicles.models import Vehicle, VehicleBrand, VehicleModel, VehicleType
from app.modules.workshops.models import (
    City,
    Province,
    SlotStatus,
    Specialty,
    TimeSlot,
    Workshop,
    WorkshopHoliday,
    WorkshopSpecialty,
    WorkshopWorkingDay,
)

TEHRAN = ZoneInfo("Asia/Tehran")
# Monday 2026-12-14 10:00 Tehran
NOW = datetime(2026, 12, 14, 10, 0, tzinfo=TEHRAN)
TODAY = NOW.date()


class World:
    """Small factory around a session; every call commits."""

    def __init__(self, db):
        self.db = db
        self._n = itertools.count(1)
        province = Province(name="تهران")
        db.add(province)
        db.flush()
        self.city = City(province_id=province.id, name="تهران")
        db.add(self.city)
        brand = VehicleBrand(name="Peugeot")
        db.add(brand)
        db.flush()
        self.model = VehicleModel(brand_id=brand.id, name="206", vehicle_type=VehicleType.CAR)
        db.add(self.model)
        db.commit()
        self.customer = self.user(UserRole.CUSTOMER)

    def user(self, role=UserRole.SHOP_MANAGER) -> User:
        n = next(self._n)
        user = User(first_name="کاربر", last_name=str(n), phone=f"0912{n:07d}", password_hash="x", role=role)
        self.db.add(user)
        self.db.commit()
        return user

    def workshop(self, lat="35.7000", lon="51.4000", *, active=True, city=None, open_all_days=True,
                 open_time=time(8), close_time=time(20), name=None) -> Workshop:
        n = next(self._n)
        shop = Workshop(
            manager_id=self.user().id,
            name=name or f"تعمیرگاه {n}",
            phone="02112345678",
            city_id=(city or self.city).id,
            address="تهران، خیابان آزادی",
            latitude=Decimal(lat),
            longitude=Decimal(lon),
            is_active=active,
            deactivated_at=None if active else datetime.now(timezone.utc),
        )
        self.db.add(shop)
        self.db.commit()
        if open_all_days:
            for weekday in range(7):
                self.db.add(WorkshopWorkingDay(
                    shop_id=shop.id, weekday=weekday, open_time=open_time, close_time=close_time))
            self.db.commit()
        return shop

    def specialty(self, shop: Workshop, name="مکانیکی خودرو") -> Specialty:
        spec = self.db.query(Specialty).filter_by(name=name).first()
        if spec is None:
            spec = Specialty(name=name, is_active=True)
            self.db.add(spec)
            self.db.flush()
        self.db.add(WorkshopSpecialty(shop_id=shop.id, specialty_id=spec.id))
        self.db.commit()
        return spec

    def slot(self, shop: Workshop, day: date, start=time(8), capacity=2,
             status=SlotStatus.OPEN) -> TimeSlot:
        end = time(start.hour + 4, start.minute)
        slot = TimeSlot(
            shop_id=shop.id, slot_date=day, start_time=start, end_time=end, capacity=capacity,
            status=status, blocked_reason="HOLIDAY" if status == SlotStatus.BLOCKED else None,
        )
        self.db.add(slot)
        self.db.commit()
        return slot

    def holiday(self, shop: Workshop, day: date) -> None:
        self.db.add(WorkshopHoliday(shop_id=shop.id, holiday_date=day, reason="تعطیلی"))
        self.db.commit()

    def appointment(self, slot: TimeSlot, status=AppointmentStatus.BOOKED) -> Appointment:
        n = next(self._n)
        vehicle = Vehicle(
            owner_id=self.customer.id, model_id=self.model.id,
            plate_left="12", plate_letter="ب", plate_serial=f"{n:03d}", plate_region="11",
        )
        self.db.add(vehicle)
        self.db.flush()
        now = datetime.now(timezone.utc)
        appt = Appointment(
            customer_id=self.customer.id, vehicle_id=vehicle.id, shop_id=slot.shop_id,
            slot_id=slot.id, status=status,
            cancelled_at=now if status == AppointmentStatus.CANCELLED else None,
        )
        self.db.add(appt)
        self.db.commit()
        return appt
