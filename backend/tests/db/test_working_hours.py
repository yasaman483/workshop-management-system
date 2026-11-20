"""Tests for the weekly working hours of a workshop (R8.1).

`workshop_working_day` is the base of the booking grid: slot templates are
validated against it, and a day without a row means the workshop is closed.
"""

import datetime

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session


def _hours(db: Session, shop_id: int, weekday: int):
    return db.execute(
        text(
            """
            SELECT open_time, close_time
              FROM workshop_working_day
             WHERE shop_id = :shop_id AND weekday = :weekday
            """
        ),
        {"shop_id": shop_id, "weekday": weekday},
    ).mappings().one()


def test_working_day_stores_hours(
    db: Session, shop: int, make_working_day
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")

    row = _hours(db, shop, 0)

    assert row["open_time"] == datetime.time(8, 0)
    assert row["close_time"] == datetime.time(18, 0)


@pytest.mark.parametrize("weekday", list(range(7)))
def test_all_seven_weekdays_are_accepted(
    shop: int, make_working_day, weekday: int
) -> None:
    """0 = شنبه ... 6 = جمعه."""
    make_working_day(shop, weekday=weekday)


def test_days_can_have_different_hours(
    db: Session, shop: int, make_working_day
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")
    make_working_day(shop, weekday=5, open_time="09:30", close_time="13:30")

    assert _hours(db, shop, 5)["open_time"] == datetime.time(9, 30)
    assert _hours(db, shop, 5)["close_time"] == datetime.time(13, 30)


@pytest.mark.parametrize("weekday", [-1, 7])
def test_weekday_outside_zero_to_six_is_rejected(
    shop: int, make_working_day, expect_error, weekday: int
) -> None:
    with expect_error(sqlstate="23514", contains="ck_working_weekday"):
        make_working_day(shop, weekday=weekday)


@pytest.mark.parametrize(
    "open_time, close_time",
    [("18:00", "08:00"), ("09:00", "09:00")],
)
def test_close_time_must_be_after_open_time(
    shop: int, make_working_day, expect_error, open_time: str, close_time: str
) -> None:
    with expect_error(sqlstate="23514", contains="ck_working_hours"):
        make_working_day(
            shop, weekday=1, open_time=open_time, close_time=close_time
        )


def test_a_weekday_cannot_be_defined_twice(
    shop: int, make_working_day, expect_error
) -> None:
    make_working_day(shop, weekday=3)

    with expect_error(sqlstate="23505"):
        make_working_day(shop, weekday=3, open_time="10:00", close_time="14:00")


def test_two_workshops_can_share_a_weekday(
    db: Session, shop: int, make_workshop, make_user, make_province, make_city,
    make_working_day,
) -> None:
    province_id = make_province("استان-ساعت-مشترک")
    city_id = make_city(province_id, "شهر-ساعت-مشترک")
    other_shop = make_workshop(manager_id=make_user(), city_id=city_id)

    make_working_day(shop, weekday=0)
    make_working_day(other_shop, weekday=0)

    rows = db.execute(
        text(
            "SELECT shop_id FROM workshop_working_day "
            "WHERE weekday = 0 AND shop_id = ANY(:ids) ORDER BY shop_id"
        ),
        {"ids": [shop, other_shop]},
    ).scalars().all()

    assert rows == sorted([shop, other_shop])


def test_working_day_requires_an_existing_workshop(
    make_working_day, expect_error
) -> None:
    with expect_error(sqlstate="23503"):
        make_working_day(999_999, weekday=0)


def test_deleting_a_workshop_removes_its_working_days(
    db: Session, shop: int, make_working_day
) -> None:
    for weekday in range(3):
        make_working_day(shop, weekday=weekday)

    db.execute(text("DELETE FROM workshop WHERE id = :shop_id"), {"shop_id": shop})

    remaining = db.execute(
        text("SELECT count(*) FROM workshop_working_day WHERE shop_id = :shop_id"),
        {"shop_id": shop},
    ).scalar_one()

    assert remaining == 0


def test_a_working_day_with_slot_templates_cannot_be_deleted(
    db: Session, shop: int, make_working_day, make_template, expect_error
) -> None:
    """The template FK (shop_id, weekday) keeps the schedule consistent."""
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    with expect_error(sqlstate="23503"):
        db.execute(
            text(
                "DELETE FROM workshop_working_day "
                "WHERE shop_id = :shop_id AND weekday = 0"
            ),
            {"shop_id": shop},
        )


def test_weekly_schedule_is_ordered_by_weekday(
    db: Session, shop: int, make_working_day
) -> None:
    make_working_day(shop, weekday=4, open_time="10:00", close_time="14:00")
    make_working_day(shop, weekday=0)
    make_working_day(shop, weekday=1)

    rows = db.execute(
        text(
            "SELECT weekday FROM workshop_working_day "
            "WHERE shop_id = :shop_id ORDER BY weekday"
        ),
        {"shop_id": shop},
    ).scalars().all()

    assert rows == [0, 1, 4]
