"""Tests for the 4-hour slot templates of a workshop (R8.1, R8.3).

A template is the recurring weekly grid: for a given weekday it defines which
4-hour windows the shop sells and how many cars fit in each. The dated rows in
``time_slot`` are generated from these templates.
"""

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session


def _templates(db: Session, shop_id: int, weekday: int):
    return db.execute(
        text(
            """
            SELECT id, start_time, end_time, capacity, is_active
              FROM workshop_slot_template
             WHERE shop_id = :shop_id AND weekday = :weekday
             ORDER BY start_time
            """
        ),
        {"shop_id": shop_id, "weekday": weekday},
    ).mappings().all()


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

def test_template_is_stored_with_its_fields(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")
    template_id = make_template(
        shop, weekday=0, start_time="08:00", end_time="12:00", capacity=3
    )

    row = db.execute(
        text(
            "SELECT start_time, end_time, capacity, is_active "
            "FROM workshop_slot_template WHERE id = :id"
        ),
        {"id": template_id},
    ).mappings().one()

    assert row["capacity"] == 3
    assert row["is_active"] is True


def test_a_day_can_have_several_templates(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="20:00")

    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_template(shop, weekday=0, start_time="12:00", end_time="16:00")
    make_template(shop, weekday=0, start_time="16:00", end_time="20:00")

    rows = _templates(db, shop, 0)

    assert len(rows) == 3
    assert [str(row["start_time"]) for row in rows] == [
        "08:00:00", "12:00:00", "16:00:00"
    ]


def test_the_same_times_on_different_weekdays_are_allowed(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    for weekday in (0, 1, 2):
        make_working_day(shop, weekday=weekday, open_time="08:00", close_time="18:00")
        make_template(shop, weekday=weekday, start_time="08:00", end_time="12:00")

    total = db.execute(
        text(
            "SELECT count(*) FROM workshop_slot_template "
            "WHERE shop_id = :shop_id AND start_time = '08:00'"
        ),
        {"shop_id": shop},
    ).scalar_one()

    assert total == 3


# ---------------------------------------------------------------------------
# Exactly four hours (ck_template_4h)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "start_time, end_time",
    [("08:00", "11:00"), ("08:00", "13:00"), ("08:00", "08:00")],
)
def test_template_must_be_exactly_four_hours(
    shop: int, make_working_day, make_template, expect_error,
    start_time: str, end_time: str,
) -> None:
    make_working_day(shop, weekday=0, open_time="06:00", close_time="23:00")

    with expect_error(sqlstate="23514", contains="ck_template_4h"):
        make_template(shop, weekday=0, start_time=start_time, end_time=end_time)


# ---------------------------------------------------------------------------
# Capacity (ck_template_capacity)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("capacity", [0, -1])
def test_template_capacity_must_be_positive(
    shop: int, make_working_day, make_template, expect_error, capacity: int
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")

    with expect_error(sqlstate="23514", contains="ck_template_capacity"):
        make_template(
            shop, weekday=0, start_time="08:00", end_time="12:00", capacity=capacity
        )


# ---------------------------------------------------------------------------
# Inside the working hours (trigger trg_slot_template_guard -> CR020)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "start_time, end_time",
    [("06:00", "10:00"), ("16:00", "20:00")],
)
def test_template_outside_working_hours_is_rejected(
    shop: int, make_working_day, make_template, expect_error,
    start_time: str, end_time: str,
) -> None:
    """The shop opens 08:00-18:00, so 06:00-10:00 and 16:00-20:00 leak out."""
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")

    with expect_error(sqlstate="CR020", contains="outside the working hours"):
        make_template(shop, weekday=0, start_time=start_time, end_time=end_time)


def test_template_touching_the_boundaries_is_accepted(
    shop: int, make_working_day, make_template
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="16:00")

    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_template(shop, weekday=0, start_time="12:00", end_time="16:00")


def test_update_outside_working_hours_is_rejected(
    db: Session, shop: int, make_working_day, make_template, expect_error
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")
    template_id = make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    with expect_error(sqlstate="CR020", contains="outside the working hours"):
        db.execute(
            text(
                "UPDATE workshop_slot_template "
                "SET start_time = '06:00', end_time = '10:00' WHERE id = :id"
            ),
            {"id": template_id},
        )


# ---------------------------------------------------------------------------
# Overlap (ex_template_no_overlap)
# ---------------------------------------------------------------------------

def test_overlapping_active_templates_are_rejected(
    shop: int, make_working_day, make_template, expect_error
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="20:00")
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    with expect_error(sqlstate="23P01"):
        make_template(shop, weekday=0, start_time="10:00", end_time="14:00")


def test_overlapping_templates_are_allowed_on_different_weekdays(
    shop: int, make_working_day, make_template
) -> None:
    for weekday in (0, 1):
        make_working_day(shop, weekday=weekday, open_time="08:00", close_time="18:00")

    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_template(shop, weekday=1, start_time="08:00", end_time="12:00")


def test_inactive_template_does_not_block_a_new_one(
    shop: int, make_working_day, make_template
) -> None:
    """The exclusion constraint is partial: it only covers is_active rows."""
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")
    make_template(
        shop, weekday=0, start_time="08:00", end_time="12:00", is_active=False
    )

    new_id = make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    assert new_id is not None


# ---------------------------------------------------------------------------
# A template needs a working day and a workshop
# ---------------------------------------------------------------------------

def test_template_without_a_working_day_is_rejected(
    shop: int, make_template, expect_error
) -> None:
    """The guard trigger fires before the FK, so the error is CR020."""
    with expect_error(sqlstate="CR020", contains="outside the working hours"):
        make_template(shop, weekday=5, start_time="08:00", end_time="12:00")


def test_template_for_an_unknown_workshop_is_rejected(
    make_template, expect_error
) -> None:
    with expect_error(sqlstate="CR020", contains="outside the working hours"):
        make_template(999_999, weekday=0, start_time="08:00", end_time="12:00")


def test_deleting_a_workshop_removes_its_templates(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="18:00")
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")

    db.execute(text("DELETE FROM workshop WHERE id = :shop_id"), {"shop_id": shop})

    remaining = db.execute(
        text("SELECT count(*) FROM workshop_slot_template WHERE shop_id = :shop_id"),
        {"shop_id": shop},
    ).scalar_one()

    assert remaining == 0


# ---------------------------------------------------------------------------
# The grid the booking page renders
# ---------------------------------------------------------------------------

def test_templates_of_a_day_are_read_in_time_order(
    db: Session, shop: int, make_working_day, make_template
) -> None:
    make_working_day(shop, weekday=0, open_time="08:00", close_time="20:00")
    make_template(shop, weekday=0, start_time="16:00", end_time="20:00")
    make_template(shop, weekday=0, start_time="08:00", end_time="12:00")
    make_template(shop, weekday=0, start_time="12:00", end_time="16:00")

    rows = _templates(db, shop, 0)

    assert [str(row["start_time"]) for row in rows] == [
        "08:00:00", "12:00:00", "16:00:00"
    ]
    assert all(row["is_active"] for row in rows)
