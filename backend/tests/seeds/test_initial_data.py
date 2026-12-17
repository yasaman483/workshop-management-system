"""Seed behaviour against the real PostgreSQL schema (needs POSTGRES_TEST_SERVER_URL)."""
import pytest
from sqlalchemy import text

from app.modules.auth.models import User
from app.seeds.initial_data import seed

PASSWORD = "Seed-Pass-1234"


def scalar(db, sql, **params):
    return db.execute(text(sql), params).scalar_one()


def snapshot(db):
    return {
        table: scalar(db, f"SELECT count(*) FROM {table}")
        for table in (
            "user_account", "workshop", "workshop_specialty", "workshop_working_day",
            "workshop_slot_template", "workshop_holiday", "time_slot", "vehicle",
            "appointment", "review", "review_report", "notification", "audit_log",
        )
    }


@pytest.fixture
def seeded(pg_session):
    stats = seed(pg_session, password=PASSWORD)
    return pg_session, stats


def test_seed_populates_all_areas(seeded):
    db, stats = seeded
    roles = dict(db.execute(text("SELECT role::text, count(*) FROM user_account GROUP BY 1")).all())
    assert roles["ADMIN"] >= 1 and roles["SHOP_MANAGER"] >= 10 and roles["CUSTOMER"] >= 10
    assert scalar(db, "SELECT count(DISTINCT city_id) FROM workshop") >= 8
    assert scalar(db, "SELECT count(*) FROM workshop WHERE is_active") >= 15
    assert scalar(db, "SELECT count(*) FROM workshop WHERE NOT is_active") >= 1
    assert scalar(db, "SELECT count(*) FROM vehicle") >= 20
    for status in ("BOOKED", "ATTENDED", "CANCELLED", "NO_SHOW"):
        assert scalar(db, "SELECT count(*) FROM appointment WHERE status = :s", s=status) >= 1
    assert scalar(db, "SELECT count(*) FROM review") >= 10
    assert scalar(db, "SELECT count(*) FROM notification") >= 10
    # every active workshop is usable: specialties, hours, upcoming open slots
    assert scalar(db, """
        SELECT count(*) FROM workshop w WHERE w.is_active AND (
            NOT EXISTS (SELECT 1 FROM workshop_specialty s WHERE s.shop_id = w.id)
         OR NOT EXISTS (SELECT 1 FROM workshop_working_day d WHERE d.shop_id = w.id)
         OR NOT EXISTS (SELECT 1 FROM time_slot t WHERE t.shop_id = w.id
                          AND t.status = 'OPEN'
                          AND t.slot_date > (now() AT TIME ZONE 'Asia/Tehran')::date))
    """) == 0


def test_seed_is_idempotent(seeded):
    db, _ = seeded
    before = snapshot(db)
    second = seed(db, password=PASSWORD)
    assert not second
    assert snapshot(db) == before


def test_relationships_are_consistent(seeded):
    db, _ = seeded
    assert scalar(db, """SELECT count(*) FROM appointment a JOIN vehicle v ON v.id = a.vehicle_id
                          WHERE v.owner_id <> a.customer_id""") == 0
    assert scalar(db, """SELECT count(*) FROM appointment a JOIN time_slot s ON s.id = a.slot_id
                          WHERE s.shop_id <> a.shop_id""") == 0
    assert scalar(db, """SELECT count(*) FROM (
                            SELECT s.id FROM time_slot s JOIN appointment a
                              ON a.slot_id = s.id AND a.status = 'BOOKED'
                            GROUP BY s.id, s.capacity HAVING count(*) > s.capacity) x""") == 0
    # active bookings are in the future, on open slots of active workshops
    assert scalar(db, """
        SELECT count(*) FROM appointment a JOIN time_slot s ON s.id = a.slot_id
          JOIN workshop w ON w.id = a.shop_id
         WHERE a.status = 'BOOKED' AND (s.status <> 'OPEN' OR NOT w.is_active
               OR s.slot_date + s.start_time <= now() AT TIME ZONE 'Asia/Tehran')""") == 0
    # holiday dates are blocked, reviews only follow attended visits
    assert scalar(db, """SELECT count(*) FROM workshop_holiday h JOIN time_slot s
                           ON s.shop_id = h.shop_id AND s.slot_date = h.holiday_date
                          WHERE s.status <> 'BLOCKED'""") == 0
    assert scalar(db, """SELECT count(*) FROM review r JOIN appointment a ON a.id = r.appointment_id
                          WHERE a.status <> 'ATTENDED'""") == 0
    # coordinates sit inside Iran's bounding box
    assert scalar(db, """SELECT count(*) FROM workshop WHERE latitude NOT BETWEEN 25 AND 40
                          OR longitude NOT BETWEEN 44 AND 64""") == 0
    assert scalar(db, "SELECT count(*) FROM sms_log") == 0


def test_passwords_are_hashed_and_texts_look_real(seeded):
    db, _ = seeded
    hashes = db.execute(text("SELECT password_hash FROM user_account")).scalars().all()
    assert hashes and all(h.startswith("$2") and PASSWORD not in h for h in hashes)
    public = db.execute(text("""
        SELECT name || ' ' || coalesce(description, '') || ' ' || address FROM workshop
        UNION ALL SELECT first_name || ' ' || last_name FROM user_account
        UNION ALL SELECT coalesce(customer_note, '') FROM appointment
        UNION ALL SELECT coalesce(comment, '') FROM review""")).scalars().all()
    blob = " ".join(public).lower()
    for word in ("آزمایشی", "نمونه", "demo", "test", "تست"):
        assert word not in blob


def test_existing_records_are_not_overwritten(pg_session):
    pg_session.execute(text("""
        INSERT INTO user_account (first_name, last_name, phone, password_hash, role)
        VALUES ('کاربر', 'قبلی', '09120000201', 'existing-hash', 'CUSTOMER')"""))
    pg_session.commit()
    seed(pg_session, password=PASSWORD)
    user = pg_session.query(User).filter_by(phone="09120000201").one()
    assert (user.first_name, user.password_hash) == ("کاربر", "existing-hash")
