"""Tests for the core workshop data: profile, address, geo location and status.

Covers requirement R1.1 (name, phone, address, location on the map, manager)
and R9.2 (deactivating a workshop).
"""

from tests.conftest import expect_error
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

def test_workshop_stores_all_profile_fields(db: Session, shop: int, unique_name) -> None:
    row = db.execute(
        text(
            """
            SELECT w.name, w.phone, w.address, w.description,
                   w.latitude, w.longitude, w.change_deadline_hours,
                   w.is_active, w.deactivated_at,
                   c.name AS city_name, p.name AS province_name,
                   u.first_name, u.last_name, u.role
              FROM workshop w
              JOIN city         c ON c.id = w.city_id
              JOIN province     p ON p.id = c.province_id
              JOIN user_account u ON u.id = w.manager_id
             WHERE w.id = :shop_id
            """
        ),
        {"shop_id": shop},
    ).mappings().one()

    assert row["name"] == "تعمیرگاه تست"
    assert row["phone"] == "02112345678"
    assert row["address"] == "خیابان تست"
    assert row["description"] is None
    assert float(row["latitude"]) == pytest.approx(35.6892)
    assert float(row["longitude"]) == pytest.approx(51.389)
    assert row["change_deadline_hours"] == 12
    assert row["is_active"] is True
    assert row["deactivated_at"] is None
    assert row["city_name"] == "تهران"
    assert row["province_name"] == unique_name("تهران")
    assert row["first_name"] == "Ali"
    assert row["last_name"] == "Manager"
    assert row["role"] == "SHOP_MANAGER"


def test_workshop_timestamps_are_set_on_insert(db: Session, shop: int) -> None:
    row = db.execute(
        text("SELECT created_at, updated_at FROM workshop WHERE id = :shop_id"),
        {"shop_id": shop},
    ).mappings().one()

    assert row["created_at"] is not None
    assert row["updated_at"] is not None


def test_workshop_updated_at_is_refreshed_by_trigger(db: Session, shop: int) -> None:
    """trg_shop_updated_at must overwrite whatever updated_at the client sends.

    Note: inside a single transaction ``now()`` is constant, so the assertion
    compares against ``now()`` rather than against the value read before.
    """
    db.execute(
        text(
            "UPDATE workshop SET name = 'نام جدید', "
            "updated_at = TIMESTAMPTZ '2000-01-01 00:00:00+00' "
            "WHERE id = :shop_id"
        ),
        {"shop_id": shop},
    )

    row = db.execute(
        text(
            "SELECT name, updated_at, now() AS tx_now "
            "FROM workshop WHERE id = :shop_id"
        ),
        {"shop_id": shop},
    ).mappings().one()

    assert row["name"] == "نام جدید"
    assert row["updated_at"] == row["tx_now"]


def test_multiple_workshops_can_share_a_manager(
    make_workshop, make_user, make_province, make_city
) -> None:
    """The schema does not limit a manager to a single workshop."""
    manager_id = make_user()
    province_id = make_province("اصفهان")
    city_id = make_city(province_id, "اصفهان")

    first = make_workshop(manager_id=manager_id, city_id=city_id, name="شعبه یک")
    second = make_workshop(manager_id=manager_id, city_id=city_id, name="شعبه دو")

    assert first != second


def test_workshops_with_the_same_name_are_allowed(
    make_workshop, make_user, make_province, make_city
) -> None:
    """Only province/city names are unique; workshop names are not."""
    province_id = make_province("استان-هم‌نام")
    city_id = make_city(province_id, "شهر-هم‌نام")

    first = make_workshop(
        manager_id=make_user(), city_id=city_id, name="تعمیرگاه هم‌نام"
    )
    second = make_workshop(
        manager_id=make_user(), city_id=city_id, name="تعمیرگاه هم‌نام"
    )

    assert first != second


# ---------------------------------------------------------------------------
# Deactivation (R9.2)
# ---------------------------------------------------------------------------

def test_workshop_can_be_deactivated(db: Session, shop: int) -> None:
    db.execute(
        text(
            """
            UPDATE workshop
               SET is_active = FALSE,
                   deactivated_at = now(),
                   deactivation_reason = 'تخلف از قوانین'
             WHERE id = :shop_id
            """
        ),
        {"shop_id": shop},
    )

    row = db.execute(
        text(
            "SELECT is_active, deactivated_at, deactivation_reason "
            "FROM workshop WHERE id = :shop_id"
        ),
        {"shop_id": shop},
    ).mappings().one()

    assert row["is_active"] is False
    assert row["deactivated_at"] is not None
    assert row["deactivation_reason"] == "تخلف از قوانین"


def test_deactivated_workshop_requires_deactivated_at(
    db: Session, shop: int, expect_error
) -> None:
    with expect_error(sqlstate="23514", contains="ck_shop_deactivation"):
        db.execute(
            text("UPDATE workshop SET is_active = FALSE WHERE id = :shop_id"),
            {"shop_id": shop},
        )


# ---------------------------------------------------------------------------
# Phone format
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "phone",
    ["02112345678", "03112345678", "05112345678", "09121234567"],
)
def test_workshop_accepts_landline_and_mobile_phones(
    make_workshop, make_user, make_province, make_city, phone: str
) -> None:
    province_id = make_province(f"استان-{phone}")
    city_id = make_city(province_id, f"شهر-{phone}")

    shop_id = make_workshop(
        manager_id=make_user(), city_id=city_id, phone=phone
    )

    assert shop_id is not None

@pytest.mark.parametrize(
    "phone, sqlstate",
    [
        ("0211234567",    "23514"),  # check constraint — too short
        ("021123456789",  "22001"),  # too long for varchar(11)
        ("0211234567a",   "23514"),  # non-digit character
        ("12345678901",   "23514"),  # does not start with a valid area code
    ],
)
def test_workshop_rejects_invalid_phones(
    make_workshop, make_user, make_province, make_city, expect_error,
    phone: str, sqlstate: str,
) -> None:
    province_id = make_province(f"استان-بد-{phone}")
    city_id = make_city(province_id, f"شهر-بد-{phone}")

    with expect_error(sqlstate=sqlstate):
        make_workshop(manager_id=make_user(), city_id=city_id, phone=phone)

# ---------------------------------------------------------------------------
# Geo coordinates (R1.1, R2.1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "latitude, longitude",
    [(35.6892, 51.389), (0, 0), (90, 180), (-90, -180), (-33.8688, 151.2093)],
)
def test_workshop_accepts_coordinates_inside_world_bounds(
    db: Session, make_workshop, make_user, make_province, make_city,
    latitude: float, longitude: float,
) -> None:
    tag = f"{latitude}-{longitude}"
    province_id = make_province(f"استان-{tag}")
    city_id = make_city(province_id, f"شهر-{tag}")

    shop_id = make_workshop(
        manager_id=make_user(),
        city_id=city_id,
        latitude=latitude,
        longitude=longitude,
    )

    row = db.execute(
        text("SELECT latitude, longitude FROM workshop WHERE id = :shop_id"),
        {"shop_id": shop_id},
    ).mappings().one()

    assert float(row["latitude"]) == pytest.approx(latitude)
    assert float(row["longitude"]) == pytest.approx(longitude)


def test_workshop_rejects_latitude_out_of_range(
    make_workshop, make_user, make_province, make_city, expect_error
) -> None:
    province_id = make_province("استان-عرض")
    city_id = make_city(province_id, "شهر-عرض")

    with expect_error(sqlstate="23514", contains="ck_shop_lat"):
        make_workshop(
            manager_id=make_user(), city_id=city_id,
            latitude=90.5, longitude=51.0,
        )


def test_workshop_rejects_longitude_out_of_range(
    make_workshop, make_user, make_province, make_city, expect_error
) -> None:
    province_id = make_province("استان-طول")
    city_id = make_city(province_id, "شهر-طول")

    with expect_error(sqlstate="23514", contains="ck_shop_lng"):
        make_workshop(
            manager_id=make_user(), city_id=city_id,
            latitude=35.0, longitude=180.5,
        )


def test_haversine_returns_zero_for_the_same_point(db: Session) -> None:
    distance = db.execute(
        text("SELECT haversine_km(35.6892, 51.389, 35.6892, 51.389)")
    ).scalar_one()

    assert float(distance) == pytest.approx(0.0, abs=1e-9)


def test_haversine_matches_known_tehran_to_isfahan_distance(db: Session) -> None:
    """Tehran (35.6892, 51.389) to Isfahan (32.6539, 51.666) is roughly 338 km."""
    distance = db.execute(
        text("SELECT haversine_km(35.6892, 51.389, 32.6539, 51.666)")
    ).scalar_one()

    assert 330 < float(distance) < 345


def test_haversine_is_symmetric(db: Session) -> None:
    forward = db.execute(
        text("SELECT haversine_km(35.6892, 51.389, 36.2972, 59.6067)")
    ).scalar_one()
    backward = db.execute(
        text("SELECT haversine_km(36.2972, 59.6067, 35.6892, 51.389)")
    ).scalar_one()

    assert float(forward) == pytest.approx(float(backward), rel=1e-9)


def test_haversine_never_exceeds_half_the_earth_circumference(db: Session) -> None:
    """Antipodal points must not blow up the asin() argument."""
    distance = db.execute(
        text("SELECT haversine_km(0, 0, 0, 180)")
    ).scalar_one()

    assert 20_000 < float(distance) < 20_020


def test_workshops_can_be_ordered_by_distance_from_a_point(
    db: Session, make_workshop, make_user, make_province, make_city
) -> None:
    """The query pattern the 'nearest workshop' feature (R2.1) will use."""
    province_id = make_province("استان-فاصله")
    city_id = make_city(province_id, "شهر-فاصله")

    near = make_workshop(
        manager_id=make_user(), city_id=city_id,
        name="نزدیک", latitude=35.6892, longitude=51.389,
    )
    far = make_workshop(
        manager_id=make_user(), city_id=city_id,
        name="دور", latitude=36.2972, longitude=59.6067,
    )

    rows = db.execute(
        text(
            """
            SELECT id, haversine_km(:lat, :lng, latitude, longitude) AS distance_km
              FROM workshop
             WHERE id = ANY(:ids)
             ORDER BY distance_km
            """
        ),
        {"lat": 35.6892, "lng": 51.389, "ids": [near, far]},
    ).mappings().all()

    assert [row["id"] for row in rows] == [near, far]
    assert float(rows[0]["distance_km"]) == pytest.approx(0.0, abs=1e-6)
    assert float(rows[1]["distance_km"]) == pytest.approx(742.17, rel=1e-3)


# ---------------------------------------------------------------------------
# Referential integrity
# ---------------------------------------------------------------------------

def test_workshop_requires_an_existing_manager(
    make_workshop, make_province, make_city, expect_error
) -> None:
    province_id = make_province("استان-مدیر")
    city_id = make_city(province_id, "شهر-مدیر")

    with expect_error(sqlstate="23503"):
        make_workshop(manager_id=999_999, city_id=city_id)


def test_workshop_requires_an_existing_city(
    make_workshop, make_user, expect_error
) -> None:
    with expect_error(sqlstate="23503"):
        make_workshop(manager_id=make_user(), city_id=999_999)


def test_deleting_a_manager_with_workshops_is_blocked(
    db: Session, shop: int, expect_error
) -> None:
    manager_id = db.execute(
        text("SELECT manager_id FROM workshop WHERE id = :shop_id"),
        {"shop_id": shop},
    ).scalar_one()

    with expect_error(sqlstate="23503"):
        db.execute(
            text("DELETE FROM user_account WHERE id = :manager_id"),
            {"manager_id": manager_id},
        )


def test_city_cannot_be_deleted_while_a_workshop_uses_it(
    db: Session, shop: int, expect_error
) -> None:
    city_id = db.execute(
        text("SELECT city_id FROM workshop WHERE id = :shop_id"),
        {"shop_id": shop},
    ).scalar_one()

    with expect_error(sqlstate="23503"):
        db.execute(text("DELETE FROM city WHERE id = :city_id"), {"city_id": city_id})


# ---------------------------------------------------------------------------
# Other constraints
# ---------------------------------------------------------------------------

def test_workshop_name_must_not_be_blank(
    make_workshop, make_user, make_province, make_city, expect_error
) -> None:
    province_id = make_province("استان-نام")
    city_id = make_city(province_id, "شهر-نام")

    with expect_error(sqlstate="23514", contains="ck_shop_name"):
        make_workshop(manager_id=make_user(), city_id=city_id, name="   ")


def test_change_deadline_cannot_be_negative(
    make_workshop, make_user, make_province, make_city, expect_error
) -> None:
    province_id = make_province("استان-مهلت")
    city_id = make_city(province_id, "شهر-مهلت")

    with expect_error(sqlstate="23514", contains="ck_shop_deadline"):
        make_workshop(
            manager_id=make_user(), city_id=city_id, change_deadline_hours=-1
        )


# ---------------------------------------------------------------------------
# Lookup helpers used by the search feature (R4.2)
# ---------------------------------------------------------------------------

def test_active_workshops_can_be_filtered_by_city(
    db: Session, make_workshop, make_user, make_province, make_city
) -> None:
    province_id = make_province("استان-جستجو")
    tehran_city = make_city(province_id, "تهران-جستجو")
    other_city = make_city(province_id, "شهر-دیگر")

    active_shop = make_workshop(
        manager_id=make_user(), city_id=tehran_city, name="فعال"
    )
    make_workshop(manager_id=make_user(), city_id=other_city, name="شهر دیگر")
    make_workshop(
        manager_id=make_user(),
        city_id=tehran_city,
        name="غیرفعال",
        is_active=False,
        deactivated_at="2026-01-01T00:00:00Z",
    )

    rows = db.execute(
        text(
            "SELECT id FROM workshop "
            "WHERE city_id = :city_id AND is_active ORDER BY id"
        ),
        {"city_id": tehran_city},
    ).scalars().all()

    assert rows == [active_shop]


def test_workshop_name_supports_partial_search(
    db: Session, make_workshop, make_user, make_province, make_city
) -> None:
    province_id = make_province("استان-جستجوی-نام")
    city_id = make_city(province_id, "شهر-جستجوی-نام")
    make_workshop(
        manager_id=make_user(), city_id=city_id, name="تعمیرگاه مکانیکی البرز"
    )
    make_workshop(manager_id=make_user(), city_id=city_id, name="تعمیرگاه برق خودرو")

    rows = db.execute(
        text("SELECT name FROM workshop WHERE city_id = :city_id AND name ILIKE '%مکانیکی%'"),
        {"city_id": city_id},
    ).scalars().all()

    assert rows == ["تعمیرگاه مکانیکی البرز"]
