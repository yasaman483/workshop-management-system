"""Verify booking integrity with actual SQL constraints, triggers and views."""

import os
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

INSERT = text("""
    INSERT INTO appointment (customer_id, vehicle_id, shop_id, slot_id)
    VALUES (:customer_id, :vehicle_id, :shop_id, :slot_id) RETURNING id
""")


def _parameters(context):
    return {
        "customer_id": context["customer_id"],
        "vehicle_id": context["vehicle_ids"][0],
        "shop_id": context["shop_id"],
        "slot_id": context["slot_ids"][0],
    }


@pytest.mark.parametrize("operation", ["insert", "update"])
@pytest.mark.parametrize("mismatch", ["customer", "workshop"])
def test_booking_rejects_mismatched_owner_or_workshop(
    postgres_booking_context, operation, mismatch,
):
    context = postgres_booking_context
    engine = context["engine"]
    parameters = _parameters(context)
    with engine.begin() as connection:
        if mismatch == "customer":
            other_id = connection.execute(text("""
                INSERT INTO user_account
                    (first_name, last_name, phone, password_hash)
                VALUES ('Other', 'Customer', '09123333333', 'unused') RETURNING id
            """)).scalar_one()
            field = "customer_id"
            expected_constraint = "fk_appt_vehicle_owner"
        else:
            other_id = connection.execute(text("""
                INSERT INTO workshop
                    (manager_id, name, phone, city_id, address, latitude, longitude)
                SELECT manager_id, 'Other workshop', phone, city_id, address,
                       latitude, longitude
                FROM workshop WHERE id = :id RETURNING id
            """), {"id": context["shop_id"]}).scalar_one()
            field = "shop_id"
            expected_constraint = "fk_appt_slot_shop"
        if operation == "update":
            appointment_id = connection.execute(INSERT, parameters).scalar_one()

    with pytest.raises(DBAPIError) as raised:
        with engine.begin() as connection:
            if operation == "insert":
                connection.execute(INSERT, {**parameters, field: other_id})
            else:
                connection.execute(text(f"""
                    UPDATE appointment SET {field} = :other_id WHERE id = :id
                """), {"other_id": other_id, "id": appointment_id})
    assert raised.value.orig.sqlstate == "23503"
    assert raised.value.orig.diag.constraint_name == expected_constraint
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT customer_id, shop_id FROM appointment
        """)).all()
        assert rows == (
            [(context["customer_id"], context["shop_id"])]
            if operation == "update" else []
        )
        assert connection.scalar(text("SELECT count(*) FROM audit_log")) == len(rows)


@pytest.mark.parametrize("capacity", [0, -1])
def test_slot_rejects_nonpositive_capacity(postgres_booking_context, capacity):
    context = postgres_booking_context
    with pytest.raises(DBAPIError) as raised:
        with context["engine"].begin() as connection:
            connection.execute(text("""
                UPDATE time_slot SET capacity = :capacity WHERE id = :id
            """), {"id": context["slot_ids"][0], "capacity": capacity})
    assert raised.value.orig.sqlstate == "23514"
    assert raised.value.orig.diag.constraint_name == "ck_slot_capacity"


@pytest.mark.parametrize("status", ["BOOKED", "CANCELLED"])
def test_cancellation_timestamp_must_match_status(postgres_booking_context, status):
    context = postgres_booking_context
    with pytest.raises(DBAPIError) as raised:
        with context["engine"].begin() as connection:
            connection.execute(text("""
                INSERT INTO appointment
                    (customer_id, vehicle_id, shop_id, slot_id, status, cancelled_at)
                VALUES (:customer_id, :vehicle_id, :shop_id, :slot_id,
                        CAST(:status AS appointment_status),
                        CASE WHEN :status = 'BOOKED' THEN now() ELSE NULL END)
            """), {**_parameters(context), "status": status})
    assert raised.value.orig.sqlstate == "23514"
    assert raised.value.orig.diag.constraint_name == "ck_appt_cancel_consistency"


@pytest.mark.parametrize("table", ["user_account", "vehicle", "workshop", "time_slot"])
def test_referenced_data_cannot_be_physically_deleted(postgres_booking_context, table):
    context = postgres_booking_context
    parameters = _parameters(context)
    referenced_id = {
        "user_account": parameters["customer_id"],
        "vehicle": parameters["vehicle_id"],
        "workshop": parameters["shop_id"],
        "time_slot": parameters["slot_id"],
    }[table]
    with context["engine"].begin() as connection:
        appointment_id = connection.execute(INSERT, parameters).scalar_one()
    with pytest.raises(DBAPIError) as raised:
        with context["engine"].begin() as connection:
            connection.execute(text(f"DELETE FROM {table} WHERE id = :id"), {
                "id": referenced_id,
            })
    assert raised.value.orig.sqlstate == "23503"
    with context["engine"].connect() as connection:
        assert connection.scalar(text("SELECT id FROM appointment")) == appointment_id
        assert connection.scalar(text(f"SELECT count(*) FROM {table} WHERE id = :id"), {
            "id": referenced_id,
        }) == 1


@pytest.mark.parametrize("status", ["CANCELLED", "ATTENDED", "NO_SHOW"])
def test_inactive_appointment_frees_capacity_and_vehicle(postgres_booking_context, status):
    context = postgres_booking_context
    with context["engine"].begin() as connection:
        old_id = connection.execute(INSERT, _parameters(context)).scalar_one()
        connection.execute(text("""
            UPDATE appointment SET status = CAST(:status AS appointment_status),
                cancelled_at = CASE WHEN :status = 'CANCELLED' THEN now() ELSE NULL END
            WHERE id = :id
        """), {"status": status, "id": old_id})
        new_id = connection.execute(INSERT, {
            **_parameters(context), "slot_id": context["slot_ids"][1],
        }).scalar_one()
        assert new_id != old_id
        assert dict(connection.execute(text("""
            SELECT slot_id, remaining_capacity FROM v_slot_availability
        """)).all()) == {context["slot_ids"][0]: 1, context["slot_ids"][1]: 0}


def test_soft_deleted_vehicle_preserves_history_but_cannot_be_booked(postgres_booking_context):
    context = postgres_booking_context
    with context["engine"].begin() as connection:
        appointment_id = connection.execute(INSERT, _parameters(context)).scalar_one()
        connection.execute(text("""
            UPDATE vehicle SET deleted_at = now() WHERE id = :id
        """), {"id": context["vehicle_ids"][0]})
    with Session(context["engine"]) as session:
        assert service.get_customer_appointment(
            session, context["customer_id"], appointment_id,
        ).vehicle_id == context["vehicle_ids"][0]
        with pytest.raises(service.VehicleNotFoundError):
            service.create_appointment(
                session, context["customer_id"], context["vehicle_ids"][0],
                context["slot_ids"][1], None,
            )
    with context["engine"].connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM appointment")) == 1


def test_capacity_cannot_be_reduced_below_existing_bookings(postgres_booking_context):
    context = postgres_booking_context
    engine = context["engine"]
    slot_id = context["slot_ids"][0]
    with engine.begin() as connection:
        connection.execute(text("UPDATE time_slot SET capacity = 2 WHERE id = :id"), {
            "id": slot_id,
        })
        for vehicle_id in context["vehicle_ids"]:
            connection.execute(INSERT, {**_parameters(context), "vehicle_id": vehicle_id})
    with pytest.raises(DBAPIError) as raised:
        with engine.begin() as connection:
            connection.execute(text("UPDATE time_slot SET capacity = 1 WHERE id = :id"), {
                "id": slot_id,
            })
    assert raised.value.orig.sqlstate == "CR004"
    with engine.connect() as connection:
        assert connection.execute(text("""
            SELECT capacity, booked_count, remaining_capacity
            FROM v_slot_availability WHERE slot_id = :id
        """), {"id": slot_id}).one() == (2, 2, 0)
    # Reducing to exactly the occupied capacity and increasing are permitted.
    with engine.begin() as connection:
        connection.execute(text("UPDATE time_slot SET capacity = 3 WHERE id = :id"), {
            "id": slot_id,
        })
        connection.execute(text("UPDATE time_slot SET capacity = 2 WHERE id = :id"), {
            "id": slot_id,
        })


def test_capacity_guard_migration_preserves_existing_bookings(
    postgres_booking_context, monkeypatch,
):
    context = postgres_booking_context
    engine = context["engine"]
    backend_dir = Path(__file__).resolve().parents[2]
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    monkeypatch.setenv("DATABASE_URL", engine.url.render_as_string(hide_password=False))
    command.stamp(config, "0006_guard_capacity_reduction")
    command.downgrade(config, "0005_booking_start_deadline")
    slot_id = context["slot_ids"][0]
    with engine.begin() as connection:
        connection.execute(text("UPDATE time_slot SET capacity = 2 WHERE id = :id"), {
            "id": slot_id,
        })
        booking_ids = [
            connection.execute(INSERT, {
                **_parameters(context), "vehicle_id": vehicle_id,
            }).scalar_one()
            for vehicle_id in context["vehicle_ids"]
        ]
    command.upgrade(config, "0006_guard_capacity_reduction")
    with pytest.raises(DBAPIError) as raised:
        with engine.begin() as connection:
            connection.execute(text("UPDATE time_slot SET capacity = 1 WHERE id = :id"), {
                "id": slot_id,
            })
    assert raised.value.orig.sqlstate == "CR004"
    with engine.connect() as connection:
        assert connection.execute(text("SELECT id FROM appointment ORDER BY id")).scalars().all() == booking_ids
        assert connection.scalar(text("SELECT capacity FROM time_slot WHERE id = :id"), {
            "id": slot_id,
        }) == 2
    command.downgrade(config, "0005_booking_start_deadline")
    with engine.begin() as connection:
        connection.execute(text("UPDATE time_slot SET capacity = 1 WHERE id = :id"), {
            "id": slot_id,
        })
        assert connection.scalar(text("SELECT count(*) FROM appointment")) == 2
