"""Tests for holidays and fn_generate_time_slots (R8.1, R8.2).

``fn_generate_time_slots(shop, from, to)`` walks every day of the range, joins
the shop's active templates whose weekday matches ``iran_weekday(date)`` and
inserts a ``time_slot`` per match. Days listed in ``workshop_holiday`` are
inserted as BLOCKED with reason 'HOLIDAY'.
"""

import datetime

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session


# Fixed week used by most tests: Saturday 2026-11-21 .. Friday 2026-11-27.
# iran_weekday: Sat=0, Sun=1, Mon=2, Tue=3, Wed=4, Thu=5, Fri=6.
SAT = datetime.date(2026, 11, 21)
FRI = datetime.date(2026, 11, 27)


def _slots(db: Session, shop_id: int):
    return db.execute(
        text(
            """
            SELECT slot_date, start_time, end_time, capacity, status,
                   blocked_reason, template_id
              FROM time_slot
             WHERE shop_id = :shop_id
             ORDER BY slot_date, start_time
            """
        ),
        {"shop_id": shop_id},
    ).mappings().all()


def _generate(db: Session, shop_id: int, start: datetime.date, end: datetime.date) -> int:
    return db.execute(
        text("SELECT fn_generate_time_slots(:shop_id, :start, :end)"),
        {"shop_id": shop_id, "start": start, "end": end},
    ).scalar_one()


def _open_weekdays(shop: int, make_working_day, weekday: int = 0,
                   open_time: str = "08:00", close_time: str = "20:00") -> None:
    make_working_day(shop, weekday=weekday, open_time=open_time, close_time=close_time)


# ---------------------------------------------------------------------------
# workshop_holiday
# ---------------------------------------------------------------------------

def test_holiday_is_stored_with_its_reason(
    db: Session, shop: int, make_holiday
) -> None:
    make_holiday(shop, "2026-11-21", "تعطیلی رسمی")

    row = db.execute(
        text(
            "SELECT holiday_date, reason FROM workshop_holiday WHERE shop_id = :shop_id"
        ),
        {"shop_id": shop},
    ).mappings().one()

    assert row["holiday_date"] == SAT
    assert row["reason"] == "تعطیلی رسمی"


def test_holiday_reason_is_optional(shop: int, make_holiday) -> None:
    make_holiday(shop, "2026-11-22")


def test_the_same_holiday_date_cannot_be_added_twice(
    shop: int, make_holiday, expect_error
) -> None:
    make_holiday(shop, "2026-11-21")

    with expect_error(sqlstate="23505"):
        make_holiday(shop, "2026-11-21")


def test_two_shops_can_share_a_holiday_date(
    db: Session, shop: int, make_workshop, make_user, make_province, make_city,
    make_holiday,
) -> None:
    province_id = make_province("استان-تعطیلات-مشترک")
    city_id = make_city(province_id, "شهر-تعطیلات-مشترک")
    other_shop = make_workshop(manager_id=make_user(), city_id=city_id)

    make_holiday(shop, "2026-11-21")
    make_holiday(other_shop, "2026-11-21")

    total = db.execute(
        text(
            "SELECT count(*) FROM workshop_holiday "
            "WHERE holiday_date = '2026-11-21' AND shop_id = ANY(:ids)"
        ),
        {"ids": [shop, other_shop]},
    ).scalar_one()

    assert total == 2


def test_deleting_a_workshop_removes_its_holidays(
    db: Session, shop: int, make_holiday
) -> None:
    make_holiday(shop, "2026-11-21")

    db.execute(text("DELETE FROM workshop WHERE id = :shop_id"), {"shop_id": shop})

    remaining = db.execute(
        text("SELECT count(*) FROM workshop_holiday WHERE shop_id = :shop_id"),
        {"shop_id": shop},
    ).scalar_one()

    assert remaining == 0


# ---------------------------------------------------------------------------
# fn_generate_time_slots — what it produces
# ---------------------------------------------------------------------------

def test_generates_one_slot_per_matching_weekday(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    """Only Saturday 2026-11-21 matches weekday 0 in this week."""
    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_template(shop, weekday=0, start_time="12:00", end_time="16:00")

    inserted = _generate(db, shop, SAT, FRI)

    assert inserted == 2
    assert [row["slot_date"] for row in _slots(db, shop)] == [SAT, SAT]


def test_generated_slot_copies_the_template(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    _open_weekdays(shop, make_working_day)
    template_id = make_template(
        shop, weekday=0, start_time="08:00", end_time="12:00", capacity=4
    )

    _generate(db, shop, SAT, SAT)

    row = _slots(db, shop)[0]

    assert row["start_time"] == datetime.time(8, 0)
    assert row["end_time"] == datetime.time(12, 0)
    assert row["capacity"] == 4
    assert row["template_id"] == template_id
    assert row["status"] == "OPEN"
    assert row["blocked_reason"] is None


def test_friday_templates_only_land_on_fridays(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    """Guards the iran_weekday mapping: Friday must be 6, not 5."""
    _open_weekdays(shop, make_working_day, weekday=6)
    make_template(shop, weekday=6, start_time="08:00", end_time="12:00")

    _generate(db, shop, SAT, FRI)

    slots = _slots(db, shop)

    assert len(slots) == 1
    assert slots[0]["slot_date"] == FRI


def test_a_single_day_range_generates_only_that_day(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    inserted = _generate(db, shop, SAT, SAT)

    assert inserted == 1
    assert _slots(db, shop)[0]["slot_date"] == SAT


def test_inactive_templates_generate_nothing(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    _open_weekdays(shop, make_working_day)
    make_template(
        shop, weekday=0, start_time="08:00", end_time="12:00", is_active=False
    )

    inserted = _generate(db, shop, SAT, FRI)

    assert inserted == 0
    assert _slots(db, shop) == []


def test_a_week_with_no_matching_weekday_generates_nothing(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    """Weekday 0 (Saturday) is not inside Sunday..Thursday."""
    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    inserted = _generate(
        db, shop, datetime.date(2026, 11, 22), datetime.date(2026, 11, 26)
    )

    assert inserted == 0


def test_generation_is_scoped_to_one_workshop(
    db: Session, shop: int, make_workshop, make_user, make_province, make_city,
    make_working_day, make_template,
) -> None:
    province_id = make_province("استان-تولید-محدود")
    city_id = make_city(province_id, "شهر-تولید-محدود")
    other_shop = make_workshop(manager_id=make_user(), city_id=city_id)

    _open_weekdays(shop, make_working_day)
    _open_weekdays(other_shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_template(other_shop, weekday=0, start_time="08:00", end_time="12:00")

    inserted = _generate(db, shop, SAT, SAT)

    assert inserted == 1
    assert len(_slots(db, shop)) == 1
    assert _slots(db, other_shop) == []


# ---------------------------------------------------------------------------
# Holidays inside the generated range (R8.2)
# ---------------------------------------------------------------------------

def test_holiday_dates_are_generated_as_blocked(
    db: Session, shop: int, make_working_day, make_template, make_holiday
) -> None:
    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_holiday(shop, "2026-11-21", "عید")

    _generate(db, shop, SAT, datetime.date(2026, 11, 28))

    rows = _slots(db, shop)

    assert [row["slot_date"] for row in rows] == [SAT, datetime.date(2026, 11, 28)]
    assert rows[0]["status"] == "BLOCKED"
    assert rows[0]["blocked_reason"] == "HOLIDAY"
    assert rows[1]["status"] == "OPEN"
    assert rows[1]["blocked_reason"] is None


def test_holidays_of_other_shops_do_not_block_this_shop(
    db: Session, shop: int, make_workshop, make_user, make_province, make_city,
    make_working_day, make_template, make_holiday,
) -> None:
    province_id = make_province("استان-تعطیل-دیگری")
    city_id = make_city(province_id, "شهر-تعطیل-دیگری")
    other_shop = make_workshop(manager_id=make_user(), city_id=city_id)

    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_holiday(other_shop, "2026-11-21")

    _generate(db, shop, SAT, SAT)

    assert _slots(db, shop)[0]["status"] == "OPEN"


# ---------------------------------------------------------------------------
# Idempotency (ON CONFLICT DO NOTHING)
# ---------------------------------------------------------------------------

def test_running_generation_twice_inserts_nothing_new(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    first = _generate(db, shop, SAT, FRI)
    second = _generate(db, shop, SAT, FRI)

    assert first == 1
    assert second == 0
    assert len(_slots(db, shop)) == 1


def test_regenerating_a_wider_range_only_adds_the_new_days(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    _generate(db, shop, SAT, SAT)
    inserted = _generate(db, shop, SAT, datetime.date(2026, 11, 28))

    assert inserted == 1
    assert len(_slots(db, shop)) == 2


# ---------------------------------------------------------------------------
# time_slot constraints reached through generation
# ---------------------------------------------------------------------------

def test_generated_slots_are_exactly_four_hours_and_positive(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    """The template constraints carry over to the generated rows."""
    _open_weekdays(shop, make_working_day)
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00", capacity=1)

    _generate(db, shop, SAT, SAT)

    row = _slots(db, shop)[0]
    start = datetime.datetime.combine(SAT, row["start_time"])
    end = datetime.datetime.combine(SAT, row["end_time"])

    assert end - start == datetime.timedelta(hours=4)
    assert row["capacity"] > 0

def test_open_slot_cannot_carry_a_blocked_reason(
    db: Session, shop: int, make_working_day, make_template, expect_error
) -> None:
    _open_weekdays(shop, make_working_day)
    template_id = make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    _generate(db, shop, SAT, SAT)

    with expect_error(sqlstate="23514", contains="ck_slot_blocked_reason"):
        db.execute(
            text(
                "UPDATE time_slot SET blocked_reason = 'HOLIDAY' "
                "WHERE shop_id = :shop_id AND template_id = :template_id"
            ),
            {"shop_id": shop, "template_id": template_id},
        )


def test_a_shop_cannot_have_two_overlapping_slots(
    db: Session, shop: int, make_working_day, make_template, expect_error
) -> None:
    """ex_slot_no_overlap — a different start time still overlaps the range."""
    _open_weekdays(shop, make_working_day)
    template_id = make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    _generate(db, shop, SAT, SAT)

    with expect_error(sqlstate="23P01"):
        db.execute(
            text(
                """
                INSERT INTO time_slot
                    (shop_id, template_id, slot_date, start_time, end_time, capacity)
                VALUES (:shop_id, :template_id, :slot_date, '10:00', '14:00', 2)
                """
            ),
            {"shop_id": shop, "template_id": template_id, "slot_date": SAT},
        )


def test_closing_remainder_reaches_availability(db, shop, make_working_day, make_template):
    _open_weekdays(shop, make_working_day, close_time="14:00")
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_template(shop, weekday=0, start_time="12:00", end_time="14:00")
    assert _generate(db, shop, SAT, SAT) == 2
    from app.modules.workshops.service import list_public_slot_availability
    rows = list_public_slot_availability(db, shop, SAT, SAT)
    assert [row["end_time"] for row in rows] == [datetime.time(12), datetime.time(14)]
