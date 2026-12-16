"""Check booking start-time rules against the production PostgreSQL trigger."""

import os
from datetime import timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.modules.bookings import service


pytestmark = pytest.mark.skipif(
    not os.getenv("POSTGRES_TEST_SERVER_URL"),
    reason="PostgreSQL test server is not configured",
)


def _started_slot(connection, shop_id):
    now = connection.scalar(text("SELECT clock_timestamp() AT TIME ZONE 'Asia/Tehran'"))
    start = now.replace(hour=min(now.hour, 20), minute=0, second=0, microsecond=0)
    end = start + timedelta(hours=4)
    # PostgreSQL supports 24:00 for the last four-hour slot of a day.
    end_time = "24:00" if end.date() != start.date() else end.time().isoformat()
    return connection.execute(text("""
        INSERT INTO time_slot
            (shop_id, slot_date, start_time, end_time, capacity)
        VALUES (:shop_id, :date, :start, CAST(:end AS time), 1)
        RETURNING id
    """), {
        "shop_id": shop_id, "date": start.date(),
        "start": start.time(), "end": end_time,
    }).scalar_one()


@pytest.mark.parametrize("operation", ["insert", "reschedule"])
def test_database_rejects_booking_a_started_but_unfinished_slot(
    postgres_booking_context, operation,
):
    context = postgres_booking_context
    engine = context["engine"]
    parameters = {
        "customer_id": context["customer_id"],
        "vehicle_id": context["vehicle_ids"][0],
        "shop_id": context["shop_id"],
        "slot_id": context["slot_ids"][0],
    }
    with engine.begin() as connection:
        started_slot = _started_slot(connection, context["shop_id"])
        if operation == "reschedule":
            appointment_id = connection.execute(text("""
                INSERT INTO appointment (customer_id, vehicle_id, shop_id, slot_id)
                VALUES (:customer_id, :vehicle_id, :shop_id, :slot_id)
                RETURNING id
            """), parameters).scalar_one()

    with pytest.raises(DBAPIError) as raised:
        with engine.begin() as connection:
            if operation == "insert":
                connection.execute(text("""
                    INSERT INTO appointment (customer_id, vehicle_id, shop_id, slot_id)
                    VALUES (:customer_id, :vehicle_id, :shop_id, :slot_id)
                """), {**parameters, "slot_id": started_slot})
            else:
                connection.execute(text("""
                    UPDATE appointment SET slot_id = :slot_id WHERE id = :id
                """), {"id": appointment_id, "slot_id": started_slot})
    assert raised.value.orig.sqlstate == "CR003"
    with engine.connect() as connection:
        assert connection.scalar(text("""
            SELECT booked_count FROM v_slot_availability WHERE slot_id = :id
        """), {"id": started_slot}) == 0
        if operation == "reschedule":
            assert connection.scalar(text("""
                SELECT slot_id FROM appointment WHERE id = :id
            """), {"id": appointment_id}) == parameters["slot_id"]
        assert connection.scalar(text("SELECT count(*) FROM audit_log")) == (
            1 if operation == "reschedule" else 0
        )


@pytest.mark.parametrize("operation", ["create", "reschedule"])
def test_slot_start_race_becomes_domain_error_and_rolls_back(
    postgres_booking_context, monkeypatch, operation,
):
    context = postgres_booking_context
    engine = context["engine"]
    old_slot, destination = context["slot_ids"]
    with Session(engine) as session:
        if operation == "reschedule":
            appointment = service.create_appointment(
                session, context["customer_id"], context["vehicle_ids"][0], old_slot, None,
            )
            appointment_id = appointment.id

        class SlotStartedError(Exception):
            sqlstate = "CR003"

        def commit_after_slot_starts():
            session.flush()
            raise DBAPIError("slot start race", {}, SlotStartedError())

        monkeypatch.setattr(session, "commit", commit_after_slot_starts)
        with pytest.raises(service.SlotUnavailableError):
            if operation == "create":
                service.create_appointment(
                    session, context["customer_id"], context["vehicle_ids"][0], destination, None,
                )
            else:
                service.reschedule_appointment(
                    session, context["customer_id"], appointment_id, destination,
                )
        assert not session.in_transaction()

    with engine.connect() as connection:
        expected_count = int(operation == "reschedule")
        assert connection.scalar(text("SELECT count(*) FROM appointment")) == expected_count
        assert connection.scalar(text("SELECT count(*) FROM audit_log")) == expected_count
        assert connection.scalar(text("""
            SELECT remaining_capacity FROM v_slot_availability WHERE slot_id = :id
        """), {"id": destination}) == 1
        if operation == "reschedule":
            assert connection.scalar(text("""
                SELECT slot_id FROM appointment WHERE id = :id
            """), {"id": appointment_id}) == old_slot


def test_start_deadline_migration_upgrade_and_downgrade_preserve_bookings(
    postgres_booking_context, monkeypatch,
):
    context = postgres_booking_context
    engine = context["engine"]
    backend_dir = Path(__file__).resolve().parents[2]
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    monkeypatch.setenv("DATABASE_URL", engine.url.render_as_string(hide_password=False))
    # The fixture has the current init schema; downgrade to simulate an existing
    # installation before upgrading it through Alembic's real revision chain.
    command.stamp(config, "0005_booking_start_deadline")
    command.downgrade(config, "0004_seed_provinces_cities")
    with engine.begin() as connection:
        started_slot = _started_slot(connection, context["shop_id"])
        connection.execute(text("UPDATE time_slot SET capacity = 2 WHERE id = :id"), {
            "id": started_slot,
        })
        first_id = connection.execute(text("""
            INSERT INTO appointment (customer_id, vehicle_id, shop_id, slot_id)
            VALUES (:customer_id, :vehicle_id, :shop_id, :slot_id) RETURNING id
        """), {
            "customer_id": context["customer_id"], "vehicle_id": context["vehicle_ids"][0],
            "shop_id": context["shop_id"], "slot_id": started_slot,
        }).scalar_one()

    command.upgrade(config, "0005_booking_start_deadline")
    parameters = {
        "customer_id": context["customer_id"], "vehicle_id": context["vehicle_ids"][1],
        "shop_id": context["shop_id"], "slot_id": started_slot,
    }
    insert = text("""
        INSERT INTO appointment (customer_id, vehicle_id, shop_id, slot_id)
        VALUES (:customer_id, :vehicle_id, :shop_id, :slot_id)
    """)
    with pytest.raises(DBAPIError) as raised:
        with engine.begin() as connection:
            connection.execute(insert, parameters)
    assert raised.value.orig.sqlstate == "CR003"
    with engine.connect() as connection:
        assert connection.execute(text("""
            SELECT id, slot_id, status FROM appointment
        """)).all() == [(first_id, started_slot, "BOOKED")]

    command.downgrade(config, "0004_seed_provinces_cities")
    with engine.begin() as connection:
        connection.execute(insert, parameters)
        assert connection.scalar(text("SELECT count(*) FROM appointment")) == 2
