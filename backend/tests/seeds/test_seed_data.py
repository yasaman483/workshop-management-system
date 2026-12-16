"""Static checks of the seed datasets; no database required."""
from collections import Counter
from datetime import date, time

from app.modules.vehicles.validators import validate_iranian_plate
from app.seeds import data
from app.seeds.initial_data import _slot_blocks, iran_weekday

CATALOG_SPECIALTIES = {
    "مکانیکی خودرو", "تعمیر موتور خودرو", "تعمیر گیربکس", "تعمیر کلاچ", "جلوبندی‌سازی",
    "تعمیر سیستم ترمز", "برق خودرو", "تعمیر کولر و بخاری خودرو", "صافکاری خودرو",
    "نقاشی خودرو", "شاسی‌کشی", "تعمیر سپر", "شیشه اتومبیل", "تزئینات و تودوزی خودرو",
    "لاستیک‌فروشی و پنچرگیری", "میزان فرمان و بالانس چرخ", "تعویض روغن و سرویس دوره‌ای",
    "باتری‌سازی", "تعمیر اگزوز", "کارواش و دیتیلینگ خودرو",
}


def test_iran_weekday_matches_sql_convention():
    assert iran_weekday(date(2026, 12, 12)) == 0  # Saturday
    assert iran_weekday(date(2026, 12, 14)) == 2  # Monday
    assert iran_weekday(date(2026, 12, 18)) == 6  # Friday


def test_slot_blocks_are_four_hours_and_fit():
    assert list(_slot_blocks("08:00", "16:00")) == [
        (time(8), time(12)), (time(12), time(16))]
    assert list(_slot_blocks("08:00", "12:00")) == [(time(8), time(12))]
    assert list(_slot_blocks("09:00", "13:00")) == [(time(9), time(13))]
    assert list(_slot_blocks("08:00", "11:00")) == []


def test_phones_and_plates_are_unique_and_valid():
    phones = [p for *_, p in data.ADMINS + data.MANAGERS + data.CUSTOMERS]
    assert len(phones) == len(set(phones))
    assert all(len(p) == 11 and p.startswith("09") and p.isdigit() for p in phones)
    plates = [v[3] for v in data.VEHICLES]
    assert len(plates) == len(set(plates))
    for plate in plates:
        validate_iranian_plate(*plate)


def test_workshop_data_is_consistent():
    managers = {m[0] for m in data.MANAGERS}
    keys = [w.key for w in data.WORKSHOPS]
    assert len(keys) == len(set(keys))
    assert len({(w.name, w.city) for w in data.WORKSHOPS}) == len(data.WORKSHOPS)
    for w in data.WORKSHOPS:
        assert w.manager in managers
        assert w.phone.isdigit() and len(w.phone) == 11 and w.phone.startswith("0")
        assert -90 <= float(w.lat) <= 90 and -180 <= float(w.lon) <= 180
        assert set(w.specialties) <= CATALOG_SPECIALTIES and w.specialties
        assert list(_slot_blocks(w.schedule.open, w.schedule.close))
        assert data.FRI not in w.schedule.days
        assert w.active or w.deactivation_reason
    assert len({w.city for w in data.WORKSHOPS}) >= 8


def test_appointment_plans_reference_known_entities():
    customers = {c[0] for c in data.CUSTOMERS}
    owner_by_plate = {v[3]: v[0] for v in data.VEHICLES}
    shops = {w.key for w in data.WORKSHOPS}
    for plan in data.APPOINTMENTS:
        assert plan.customer in customers and plan.workshop in shops
        assert owner_by_plate[plan.plate] == plan.customer
        assert plan.status in {"BOOKED", "ATTENDED", "CANCELLED", "NO_SHOW"}
        if plan.review or plan.customer_review:
            assert plan.status == "ATTENDED"
    booked = Counter(p.plate for p in data.APPOINTMENTS if p.status == "BOOKED")
    assert max(booked.values()) == 1  # one active appointment per vehicle


def test_public_text_has_no_placeholder_wording():
    banned = ("آزمایشی", "نمونه", "demo", "test", "تست")
    texts = [w.name + w.description + w.address for w in data.WORKSHOPS]
    texts += [p.note or "" for p in data.APPOINTMENTS]
    texts += [(p.review or ("", ""))[1] for p in data.APPOINTMENTS]
    lowered = " ".join(texts).lower()
    assert not [b for b in banned if b in lowered]
