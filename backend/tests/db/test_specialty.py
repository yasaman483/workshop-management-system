"""Tests for specialties and the workshop <-> specialty link table.

Covers requirement R1.3 (managing the specialties and service types a
workshop offers) and R9.3 (the admin managing the specialty catalogue).
"""

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session


# ---------------------------------------------------------------------------
# specialty catalogue
# ---------------------------------------------------------------------------

def test_specialty_defaults_to_active(db: Session, make_specialty, unique_name) -> None:
    specialty_id = make_specialty("مکانیکی")

    row = db.execute(
        text("SELECT name, is_active FROM specialty WHERE id = :id"),
        {"id": specialty_id},
    ).mappings().one()

    assert row["name"] == unique_name("مکانیکی")
    assert row["is_active"] is True


def test_specialty_name_is_unique(make_specialty, expect_error) -> None:
    make_specialty("برق خودرو")

    with expect_error(sqlstate="23505"):
        make_specialty("برق خودرو")


def test_specialty_can_be_deactivated_without_deleting_it(
    db: Session, make_specialty
) -> None:
    """R9.3 — old workshops keep their link when a specialty is retired."""
    specialty_id = make_specialty("صافکاری")

    db.execute(
        text("UPDATE specialty SET is_active = FALSE WHERE id = :id"),
        {"id": specialty_id},
    )

    row = db.execute(
        text("SELECT is_active FROM specialty WHERE id = :id"),
        {"id": specialty_id},
    ).scalar_one()

    assert row is False


# ---------------------------------------------------------------------------
# workshop_specialty
# ---------------------------------------------------------------------------

def test_workshop_can_be_linked_to_a_specialty(
    db: Session, shop: int, make_specialty
) -> None:
    specialty_id = make_specialty("مکانیکی")

    db.execute(
        text(
            "INSERT INTO workshop_specialty (shop_id, specialty_id) "
            "VALUES (:shop_id, :specialty_id)"
        ),
        {"shop_id": shop, "specialty_id": specialty_id},
    )

    rows = db.execute(
        text(
            "SELECT specialty_id FROM workshop_specialty WHERE shop_id = :shop_id"
        ),
        {"shop_id": shop},
    ).scalars().all()

    assert rows == [specialty_id]


def test_workshop_can_have_several_specialties(
    db: Session, shop: int, make_specialty
) -> None:
    ids = [make_specialty(name) for name in ("مکانیکی", "برق خودرو", "صافکاری")]

    for specialty_id in ids:
        db.execute(
            text(
                "INSERT INTO workshop_specialty (shop_id, specialty_id) "
                "VALUES (:shop_id, :specialty_id)"
            ),
            {"shop_id": shop, "specialty_id": specialty_id},
        )

    rows = db.execute(
        text(
            "SELECT specialty_id FROM workshop_specialty "
            "WHERE shop_id = :shop_id ORDER BY specialty_id"
        ),
        {"shop_id": shop},
    ).scalars().all()

    assert rows == sorted(ids)


def test_a_specialty_can_be_offered_by_several_workshops(
    db: Session, shop: int, make_workshop, make_user, make_province, make_city,
    make_specialty,
) -> None:
    province_id = make_province("استان-تخصص-مشترک")
    city_id = make_city(province_id, "شهر-تخصص-مشترک")
    second_shop = make_workshop(manager_id=make_user(), city_id=city_id)
    specialty_id = make_specialty("مکانیکی")

    for shop_id in (shop, second_shop):
        db.execute(
            text(
                "INSERT INTO workshop_specialty (shop_id, specialty_id) "
                "VALUES (:shop_id, :specialty_id)"
            ),
            {"shop_id": shop_id, "specialty_id": specialty_id},
        )

    rows = db.execute(
        text(
            "SELECT shop_id FROM workshop_specialty "
            "WHERE specialty_id = :specialty_id ORDER BY shop_id"
        ),
        {"specialty_id": specialty_id},
    ).scalars().all()

    assert rows == sorted([shop, second_shop])


def test_the_same_specialty_cannot_be_linked_twice(
    db: Session, shop: int, make_specialty, expect_error
) -> None:
    specialty_id = make_specialty("مکانیکی")

    db.execute(
        text(
            "INSERT INTO workshop_specialty (shop_id, specialty_id) "
            "VALUES (:shop_id, :specialty_id)"
        ),
        {"shop_id": shop, "specialty_id": specialty_id},
    )

    with expect_error(sqlstate="23505"):
        db.execute(
            text(
                "INSERT INTO workshop_specialty (shop_id, specialty_id) "
                "VALUES (:shop_id, :specialty_id)"
            ),
            {"shop_id": shop, "specialty_id": specialty_id},
        )


def test_link_requires_an_existing_specialty(
    db: Session, shop: int, expect_error
) -> None:
    with expect_error(sqlstate="23503"):
        db.execute(
            text(
                "INSERT INTO workshop_specialty (shop_id, specialty_id) "
                "VALUES (:shop_id, 999999)"
            ),
            {"shop_id": shop},
        )


def test_link_requires_an_existing_workshop(
    db: Session, make_specialty, expect_error
) -> None:
    specialty_id = make_specialty("مکانیکی")

    with expect_error(sqlstate="23503"):
        db.execute(
            text(
                "INSERT INTO workshop_specialty (shop_id, specialty_id) "
                "VALUES (999999, :specialty_id)"
            ),
            {"specialty_id": specialty_id},
        )


def test_deleting_a_workshop_removes_its_links(
    db: Session, shop: int, make_specialty
) -> None:
    specialty_id = make_specialty("مکانیکی")
    db.execute(
        text(
            "INSERT INTO workshop_specialty (shop_id, specialty_id) "
            "VALUES (:shop_id, :specialty_id)"
        ),
        {"shop_id": shop, "specialty_id": specialty_id},
    )

    db.execute(text("DELETE FROM workshop WHERE id = :shop_id"), {"shop_id": shop})

    remaining = db.execute(
        text("SELECT count(*) FROM workshop_specialty WHERE shop_id = :shop_id"),
        {"shop_id": shop},
    ).scalar_one()

    assert remaining == 0


def test_deleting_a_specialty_in_use_is_blocked(
    db: Session, shop: int, make_specialty, expect_error
) -> None:
    """specialty_id has no ON DELETE CASCADE: the catalogue stays intact."""
    specialty_id = make_specialty("مکانیکی")
    db.execute(
        text(
            "INSERT INTO workshop_specialty (shop_id, specialty_id) "
            "VALUES (:shop_id, :specialty_id)"
        ),
        {"shop_id": shop, "specialty_id": specialty_id},
    )

    with expect_error(sqlstate="23503"):
        db.execute(
            text("DELETE FROM specialty WHERE id = :id"), {"id": specialty_id}
        )


def test_inactive_specialty_keeps_link_but_is_excluded_from_listing(
    db: Session, shop: int, make_specialty
) -> None:
    specialty_id = make_specialty("تعلیق‌شده")
    params = {"shop": shop, "id": specialty_id}
    db.execute(
        text("INSERT INTO workshop_specialty (shop_id, specialty_id) VALUES (:shop, :id)"),
        params,
    )
    db.execute(text("UPDATE specialty SET is_active = FALSE WHERE id = :id"), params)

    linked, active = db.execute(
        text("""
            SELECT count(*), count(*) FILTER (WHERE s.is_active)
              FROM workshop_specialty ws
              JOIN specialty s ON s.id = ws.specialty_id
             WHERE ws.shop_id = :shop AND s.id = :id
        """),
        params,
    ).one()

    assert linked == 1
    assert active == 0


# ---------------------------------------------------------------------------
# Query patterns the API will use
# ---------------------------------------------------------------------------

def test_workshops_can_be_filtered_by_specialty(
    db: Session, shop: int, make_workshop, make_user, make_province, make_city,
    make_specialty, unique_name,
) -> None:
    """R4.2 — search workshops by specialty."""
    province_id = make_province("استان-فیلتر-تخصص")
    city_id = make_city(province_id, "شهر-فیلتر-تخصص")
    other_shop = make_workshop(manager_id=make_user(), city_id=city_id)

    mechanics = make_specialty("مکانیکی")
    db.execute(
        text(
            "INSERT INTO workshop_specialty (shop_id, specialty_id) "
            "VALUES (:shop_id, :specialty_id)"
        ),
        {"shop_id": shop, "specialty_id": mechanics},
    )

    rows = db.execute(
        text(
            """
            SELECT w.id
              FROM workshop w
              JOIN workshop_specialty ws ON ws.shop_id = w.id
              JOIN specialty s           ON s.id = ws.specialty_id
             WHERE s.name = :name AND w.is_active
             ORDER BY w.id
            """
        ),
        {"name": unique_name("مکانیکی")},
    ).scalars().all()

    assert rows == [shop]
    assert other_shop not in rows


def test_specialty_list_of_a_workshop_returns_names(
    db: Session, shop: int, make_specialty, unique_name
) -> None:
    for name in ("برق خودرو", "مکانیکی"):
        specialty_id = make_specialty(name)
        db.execute(
            text(
                "INSERT INTO workshop_specialty (shop_id, specialty_id) "
                "VALUES (:shop_id, :specialty_id)"
            ),
            {"shop_id": shop, "specialty_id": specialty_id},
        )

    names = db.execute(
        text(
            """
            SELECT s.name
              FROM workshop_specialty ws
              JOIN specialty s ON s.id = ws.specialty_id
             WHERE ws.shop_id = :shop_id
             ORDER BY s.name
            """
        ),
        {"shop_id": shop},
    ).scalars().all()

    assert names == [unique_name("برق خودرو"), unique_name("مکانیکی")]
