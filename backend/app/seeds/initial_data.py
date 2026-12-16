"""Populate an empty (or partly filled) database with realistic initial data.

Usage (inside the backend container):

    python -m app.seeds

Design rules
* Idempotent: every record is looked up by a natural key first (phone, plate,
  workshop name + city, ...). Existing rows are never modified or deleted.
* All work happens in a single transaction; any failure rolls everything back.
* Passwords are hashed with the application's own bcrypt helper. The seed
  password comes from ``SEED_USER_PASSWORD`` (see docs/seed-data.md).
* No SMS rows are created, so seeding can never trigger a real SMS.
"""
import os
import sys
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.modules.auth.models import User, UserRole
from app.modules.bookings.models import Appointment, AppointmentStatus
from app.modules.notifications.events import format_slot
from app.modules.notifications.models import Notification, NotificationType
from app.modules.reviews.models import ReportStatus, Review, ReviewReport, ReviewTarget
from app.modules.vehicles.models import Vehicle, VehicleBrand, VehicleModel, VehicleType
from app.modules.workshops.models import (
    City,
    Province,
    SlotStatus,
    Specialty,
    TimeSlot,
    Workshop,
    WorkshopHoliday,
    WorkshopSlotTemplate,
    WorkshopSpecialty,
    WorkshopWorkingDay,
)
from app.seeds import data

TEHRAN = ZoneInfo("Asia/Tehran")
UTC = timezone.utc
DEFAULT_PASSWORD = "Workshop@2026"
PAST_DAYS = 35
FUTURE_DAYS = 35


def iran_weekday(d: date) -> int:
    """0 = Saturday ... 6 = Friday (mirrors the SQL function iran_weekday)."""
    return (d.weekday() + 2) % 7


def _t(value: str) -> time:
    hour, minute = value.split(":")
    return time(int(hour), int(minute))


def _slot_blocks(open_: str, close: str):
    """Consecutive four-hour blocks that fit between open and close."""
    start = datetime.combine(date.min, _t(open_))
    limit = datetime.combine(date.min, _t(close))
    while start + timedelta(hours=4) <= limit:
        yield start.time(), (start + timedelta(hours=4)).time()
        start += timedelta(hours=4)


def _tehran_dt(d: date, t: time) -> datetime:
    return datetime.combine(d, t, tzinfo=TEHRAN).astimezone(UTC)


class Seeder:
    def __init__(self, db: Session, password: str, today: date | None = None):
        self.db = db
        self.password = password
        self.now = datetime.now(UTC)
        self.today = today or datetime.now(TEHRAN).date()
        self.stats: Counter = Counter()
        self.users: dict[str, User] = {}
        self.shops: dict[str, Workshop] = {}
        self.vehicles: dict[tuple, Vehicle] = {}

    # ------------------------------------------------------------ reference
    def province(self, name: str) -> Province:
        obj = self.db.scalar(select(Province).where(Province.name == name))
        if obj is None:
            obj = Province(name=name)
            self.db.add(obj)
            self.db.flush()
            self.stats["provinces created"] += 1
        return obj

    def city(self, province: str, name: str) -> City:
        prov = self.province(province)
        obj = self.db.scalar(
            select(City).where(City.province_id == prov.id, City.name == name)
        )
        if obj is None:
            obj = City(province_id=prov.id, name=name)
            self.db.add(obj)
            self.db.flush()
            self.stats["cities created"] += 1
        return obj

    def specialty(self, name: str) -> Specialty:
        obj = self.db.scalar(select(Specialty).where(Specialty.name == name))
        if obj is None:
            obj = Specialty(name=name, is_active=True)
            self.db.add(obj)
            self.db.flush()
            self.stats["specialties created"] += 1
        return obj

    def vehicle_model(self, brand: str, model: str) -> VehicleModel:
        b = self.db.scalar(select(VehicleBrand).where(VehicleBrand.name == brand))
        if b is None:
            b = VehicleBrand(name=brand)
            self.db.add(b)
            self.db.flush()
        m = self.db.scalar(
            select(VehicleModel).where(
                VehicleModel.brand_id == b.id, VehicleModel.name == model
            )
        )
        if m is None:
            m = VehicleModel(brand_id=b.id, name=model, vehicle_type=VehicleType.CAR)
            self.db.add(m)
            self.db.flush()
            self.stats["vehicle models created"] += 1
        return m

    # ---------------------------------------------------------------- users
    def _user(self, key, first, last, phone, role) -> None:
        user = self.db.scalar(select(User).where(User.phone == phone))
        if user is None:
            user = User(
                first_name=first,
                last_name=last,
                phone=phone,
                password_hash=hash_password(self.password),
                role=role,
                is_active=True,
            )
            self.db.add(user)
            self.db.flush()
            self.stats[f"users created ({role.value})"] += 1
        self.users[key] = user

    def seed_users(self) -> None:
        for key, first, last, phone in data.ADMINS:
            self._user(key, first, last, phone, UserRole.ADMIN)
        for key, first, last, phone in data.MANAGERS:
            self._user(key, first, last, phone, UserRole.SHOP_MANAGER)
        for key, first, last, phone in data.CUSTOMERS:
            self._user(key, first, last, phone, UserRole.CUSTOMER)

    # -------------------------------------------------------------- vehicles
    def seed_vehicles(self) -> None:
        for owner, brand, model, plate in data.VEHICLES:
            left, letter, serial, region = plate
            existing = self.db.scalar(
                select(Vehicle).where(
                    Vehicle.plate_left == left,
                    Vehicle.plate_letter == letter,
                    Vehicle.plate_serial == serial,
                    Vehicle.plate_region == region,
                    Vehicle.deleted_at.is_(None),
                )
            )
            if existing is not None:
                self.vehicles[plate] = existing
                continue
            vehicle = Vehicle(
                owner_id=self.users[owner].id,
                model_id=self.vehicle_model(brand, model).id,
                plate_left=left,
                plate_letter=letter,
                plate_serial=serial,
                plate_region=region,
            )
            self.db.add(vehicle)
            self.db.flush()
            self.vehicles[plate] = vehicle
            self.stats["vehicles created"] += 1

    # ------------------------------------------------------------- workshops
    def seed_workshops(self) -> None:
        for ws in data.WORKSHOPS:
            city = self.city(ws.province, ws.city)
            shop = self.db.scalar(
                select(Workshop).where(
                    Workshop.name == ws.name, Workshop.city_id == city.id
                )
            )
            if shop is None:
                shop = Workshop(
                    manager_id=self.users[ws.manager].id,
                    name=ws.name,
                    phone=ws.phone,
                    city_id=city.id,
                    address=ws.address,
                    latitude=Decimal(ws.lat),
                    longitude=Decimal(ws.lon),
                    description=ws.description,
                    change_deadline_hours=ws.deadline_hours,
                    is_active=ws.active,
                    deactivated_at=None if ws.active else self.now - timedelta(days=12),
                    deactivation_reason=None if ws.active else ws.deactivation_reason,
                )
                self.db.add(shop)
                self.db.flush()
                self.stats["workshops created"] += 1
            self.shops[ws.key] = shop

            have = set(
                self.db.scalars(
                    select(WorkshopSpecialty.specialty_id).where(
                        WorkshopSpecialty.shop_id == shop.id
                    )
                )
            )
            for name in ws.specialties:
                spec = self.specialty(name)
                if spec.id not in have:
                    self.db.add(WorkshopSpecialty(shop_id=shop.id, specialty_id=spec.id))
                    self.stats["workshop specialties linked"] += 1

            has_days = self.db.scalar(
                select(func.count()).select_from(WorkshopWorkingDay).where(
                    WorkshopWorkingDay.shop_id == shop.id
                )
            )
            if not has_days:
                self._schedule(shop, ws.schedule)
        self.db.flush()

    def _schedule(self, shop: Workshop, sch: data.Schedule) -> None:
        for weekday in sch.days:
            close = sch.thursday_close if (weekday == data.THU and sch.thursday_close) else sch.close
            self.db.add(
                WorkshopWorkingDay(
                    shop_id=shop.id,
                    weekday=weekday,
                    open_time=_t(sch.open),
                    close_time=_t(close),
                )
            )
            self.db.flush()
            for start, end in _slot_blocks(sch.open, close):
                self.db.add(
                    WorkshopSlotTemplate(
                        shop_id=shop.id,
                        weekday=weekday,
                        start_time=start,
                        end_time=end,
                        capacity=sch.capacity,
                        is_active=True,
                    )
                )
            self.stats["working days created"] += 1
        self.db.flush()

    def seed_holidays(self) -> None:
        for ws in data.WORKSHOPS:
            if ws.holiday is None:
                continue
            shop = self.shops[ws.key]
            if self.db.scalar(
                select(func.count()).select_from(WorkshopHoliday).where(
                    WorkshopHoliday.shop_id == shop.id
                )
            ):
                continue
            offset, reason = ws.holiday
            day = self.today + timedelta(days=offset)
            while iran_weekday(day) not in ws.schedule.days:
                day += timedelta(days=1)
            self.db.add(WorkshopHoliday(shop_id=shop.id, holiday_date=day, reason=reason))
            self.db.flush()
            # Slots may already exist for that day; block the ones nobody booked.
            self.db.execute(
                text(
                    """
                    UPDATE time_slot SET status = 'BLOCKED', blocked_reason = 'HOLIDAY'
                     WHERE shop_id = :shop AND slot_date = :day AND status = 'OPEN'
                       AND NOT EXISTS (SELECT 1 FROM appointment a
                                        WHERE a.slot_id = time_slot.id AND a.status = 'BOOKED')
                    """
                ),
                {"shop": shop.id, "day": day},
            )
            self.stats["holidays created"] += 1

    def generate_slots(self) -> None:
        for shop in self.shops.values():
            created = self.db.execute(
                text("SELECT fn_generate_time_slots(:s, :a, :b)"),
                {
                    "s": shop.id,
                    "a": self.today - timedelta(days=PAST_DAYS),
                    "b": self.today + timedelta(days=FUTURE_DAYS),
                },
            ).scalar_one()
            if created:
                self.stats["time slots generated"] += created

    # ---------------------------------------------------------- appointments
    def _pick_slot(self, shop: Workshop, kind: str, rank: int) -> TimeSlot | None:
        stmt = select(TimeSlot).where(
            TimeSlot.shop_id == shop.id, TimeSlot.status == SlotStatus.OPEN
        )
        if kind == "future":
            stmt = stmt.where(TimeSlot.slot_date > self.today).order_by(
                TimeSlot.slot_date, TimeSlot.start_time
            )
        else:
            stmt = stmt.where(TimeSlot.slot_date < self.today).order_by(
                TimeSlot.slot_date.desc(), TimeSlot.start_time.desc()
            )
        return self.db.scalars(stmt.offset(rank).limit(1)).first()

    def _booked(self, slot_id: int) -> int:
        return self.db.scalar(
            select(func.count(Appointment.id)).where(
                Appointment.slot_id == slot_id,
                Appointment.status == AppointmentStatus.BOOKED,
            )
        )

    def seed_appointments(self) -> None:
        self.appointments: list[tuple[data.AppointmentSeed, Appointment]] = []
        for plan in data.APPOINTMENTS:
            shop = self.shops[plan.workshop]
            vehicle = self.vehicles[plan.plate]
            customer = self.users[plan.customer]
            status = AppointmentStatus(plan.status)

            existing = self.db.scalar(
                select(Appointment).where(
                    Appointment.vehicle_id == vehicle.id,
                    Appointment.shop_id == shop.id,
                    Appointment.status == status,
                    Appointment.customer_note.is_not_distinct_from(plan.note),
                )
            )
            if existing is not None:
                self.appointments.append((plan, existing))
                continue

            if status == AppointmentStatus.BOOKED and self.db.scalar(
                select(Appointment.id).where(
                    Appointment.vehicle_id == vehicle.id,
                    Appointment.status == AppointmentStatus.BOOKED,
                ).limit(1)
            ):
                self.stats["appointments skipped (vehicle already booked)"] += 1
                continue

            slot = self._pick_slot(shop, plan.kind, plan.rank)
            if slot is None:
                self.stats["appointments skipped (no slot)"] += 1
                continue
            if status == AppointmentStatus.BOOKED and self._booked(slot.id) >= slot.capacity:
                self.stats["appointments skipped (slot full)"] += 1
                continue

            start = _tehran_dt(slot.slot_date, slot.start_time)
            end = _tehran_dt(slot.slot_date, slot.end_time)
            created = min(start - timedelta(days=5), self.now - timedelta(hours=3))
            appt = Appointment(
                customer_id=customer.id,
                vehicle_id=vehicle.id,
                shop_id=shop.id,
                slot_id=slot.id,
                status=status,
                customer_note=plan.note,
                shop_note=plan.shop_note,
                created_at=created,
                status_changed_at=created,
                updated_at=created,
            )
            if status in (AppointmentStatus.ATTENDED, AppointmentStatus.NO_SHOW):
                appt.status_changed_at = end
                appt.updated_at = end
            elif status == AppointmentStatus.CANCELLED:
                cancelled_at = min(start - timedelta(days=2), self.now - timedelta(hours=1))
                appt.cancelled_at = cancelled_at
                appt.cancelled_by = customer.id
                appt.cancel_reason = plan.cancel_reason
                appt.status_changed_at = cancelled_at
                appt.updated_at = cancelled_at
            self.db.add(appt)
            self.db.flush()
            self.appointments.append((plan, appt))
            self.stats[f"appointments created ({plan.status})"] += 1

    # --------------------------------------------------------------- reviews
    def seed_reviews(self) -> None:
        self.reviews: dict[tuple[str, str], Review] = {}
        for plan, appt in self.appointments:
            if appt.status != AppointmentStatus.ATTENDED:
                continue
            shop = self.shops[plan.workshop]
            end = appt.status_changed_at
            for target, reviewer_id, payload in (
                (ReviewTarget.SHOP, appt.customer_id, plan.review),
                (ReviewTarget.CUSTOMER, shop.manager_id, plan.customer_review),
            ):
                if payload is None:
                    continue
                review = self.db.scalar(
                    select(Review).where(
                        Review.appointment_id == appt.id,
                        Review.reviewer_id == reviewer_id,
                        Review.target_type == target,
                    )
                )
                if review is None:
                    rating, comment = payload
                    stamp = end + timedelta(hours=20)
                    review = Review(
                        appointment_id=appt.id,
                        reviewer_id=reviewer_id,
                        target_type=target,
                        rating=rating,
                        comment=comment,
                        created_at=stamp,
                        updated_at=stamp,
                    )
                    self.db.add(review)
                    self.db.flush()
                    self.stats[f"reviews created ({target.value})"] += 1
                if target == ReviewTarget.SHOP:
                    self.reviews[(plan.customer, plan.workshop)] = review

    def seed_review_reports(self) -> None:
        admin = self.users[data.ADMINS[0][0]]
        for customer, workshop, reason, resolution in data.REVIEW_REPORTS:
            review = self.reviews.get((customer, workshop))
            if review is None:
                continue
            reporter = self.shops[workshop].manager_id
            if self.db.scalar(
                select(ReviewReport.id).where(
                    ReviewReport.review_id == review.id,
                    ReviewReport.reporter_id == reporter,
                )
            ):
                continue
            created = review.created_at + timedelta(days=1)
            report = ReviewReport(
                review_id=review.id,
                reporter_id=reporter,
                reason=reason,
                status=ReportStatus.PENDING,
                created_at=created,
            )
            if resolution == "DISMISSED":
                report.status = ReportStatus.DISMISSED
                report.resolved_by = admin.id
                report.resolved_at = created + timedelta(days=1)
                report.resolution_note = "پس از بررسی، محتوای نظر مغایر با قوانین نبود."
            self.db.add(report)
            self.db.flush()
            self.stats["review reports created"] += 1

    # --------------------------------------------------------- notifications
    def _notify(self, appt, shop, slot, ntype, title, body, stamp, read) -> None:
        if self.db.scalar(
            select(Notification.id).where(
                Notification.appointment_id == appt.id,
                Notification.type == ntype,
            )
        ):
            return
        self.db.add(
            Notification(
                user_id=appt.customer_id,
                appointment_id=appt.id,
                type=ntype,
                title=title,
                body=body,
                is_read=read,
                read_at=stamp + timedelta(hours=1) if read else None,
                created_at=stamp,
            )
        )
        self.stats["notifications created"] += 1

    def seed_notifications(self) -> None:
        counter = 0
        for plan, appt in self.appointments:
            shop = self.shops[plan.workshop]
            slot = self.db.get(TimeSlot, appt.slot_id)
            label = f"نوبت شماره {appt.id} در تعمیرگاه «{shop.name}»"
            when = format_slot(slot)
            past = plan.kind == "past"
            counter += 1
            read = past or counter % data.NOTIFICATION_READ_EVERY == 0
            self._notify(
                appt, shop, slot, NotificationType.APPOINTMENT_BOOKED,
                "تأیید نوبت", f"{label} برای {when} ثبت و تأیید شد.",
                appt.created_at, read,
            )
            if appt.status == AppointmentStatus.CANCELLED:
                body = f"{label} برای {when} لغو شد."
                if appt.cancel_reason:
                    body += f" دلیل لغو: {appt.cancel_reason}"
                self._notify(
                    appt, shop, slot, NotificationType.APPOINTMENT_CANCELLED,
                    "لغو نوبت", body, appt.cancelled_at, read,
                )
            elif appt.status in (AppointmentStatus.ATTENDED, AppointmentStatus.NO_SHOW):
                text_ = (
                    "حضور شما در تعمیرگاه ثبت شد." if appt.status == AppointmentStatus.ATTENDED
                    else "عدم حضور شما در زمان نوبت ثبت شد."
                )
                self._notify(
                    appt, shop, slot, NotificationType.APPOINTMENT_STATUS_CHANGED,
                    "تغییر وضعیت نوبت", f"{label}: {text_}",
                    appt.status_changed_at, True,
                )

    # ------------------------------------------------------------------ run
    def run(self) -> Counter:
        self.seed_users()
        self.seed_vehicles()
        self.seed_workshops()
        self.seed_holidays()
        self.generate_slots()
        self.seed_appointments()
        self.seed_reviews()
        self.seed_review_reports()
        self.seed_notifications()
        return self.stats


def seed(db: Session, password: str | None = None, today: date | None = None) -> Counter:
    """Seed inside the caller's session and commit; roll back on any error."""
    seeder = Seeder(db, password or os.environ.get("SEED_USER_PASSWORD") or DEFAULT_PASSWORD, today)
    try:
        stats = seeder.run()
        db.commit()
    except Exception:
        db.rollback()
        raise
    return stats


def main() -> int:
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        stats = seed(db)
    if not stats:
        print("Initial data already present; nothing to do.")
    for label, count in sorted(stats.items()):
        print(f"{label}: {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
