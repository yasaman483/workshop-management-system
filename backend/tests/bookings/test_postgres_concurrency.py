"""Exercise real PostgreSQL locks, constraints and rollback with two connections."""

import os
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Event
from time import monotonic

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.modules.bookings import service
from app.modules.bookings.models import Appointment


pytestmark = pytest.mark.skipif(
    not os.getenv("POSTGRES_TEST_SERVER_URL"),
    reason="PostgreSQL test server is not configured",
)

INSERT_BOOKING = text("""
    INSERT INTO appointment (customer_id, vehicle_id, shop_id, slot_id)
    VALUES (:customer_id, :vehicle_id, :shop_id, :slot_id)
    RETURNING id
""")


def _attempt_booking(engine, parameters, mode, worker_pids):
    try:
        with Session(engine) as session:
            session.execute(text("SET LOCAL statement_timeout = '10s'"))
            session.execute(text("SET LOCAL lock_timeout = '10s'"))
            worker_pids.put(session.scalar(text("SELECT pg_backend_pid()")))
            if mode == "service":
                appointment = service.create_appointment(
                    session,
                    customer_id=parameters["customer_id"],
                    vehicle_id=parameters["vehicle_id"],
                    slot_id=parameters["slot_id"],
                    customer_note=None,
                )
                return ("created", appointment.id)
            appointment_id = session.execute(
                INSERT_BOOKING, parameters
            ).scalar_one()
            session.commit()
            return ("created", appointment_id)
    except service.SlotFullError:
        return ("slot_full",)
    except service.ActiveAppointmentExistsError:
        return ("active_appointment_exists",)
    except DBAPIError as exc:
        return ("database_error", exc.orig.sqlstate, exc.orig.diag.constraint_name)


def _wait_for_contention(engine, worker_pid, holder_pid, future):
    """Confirm an actual database lock wait before releasing the first writer."""
    deadline = monotonic() + 5
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as monitor:
        while monotonic() < deadline:
            if monitor.scalar(text("""
                SELECT :holder_pid = ANY(pg_blocking_pids(:worker_pid))
            """), {"holder_pid": holder_pid, "worker_pid": worker_pid}):
                return
            if future.done():
                pytest.fail(f"Second writer did not wait: {future.result()!r}")
            Event().wait(0.02)
    pytest.fail("Second writer did not reach the expected PostgreSQL lock wait")


@pytest.mark.parametrize("mode", ["sql", "service"])
@pytest.mark.parametrize("conflict", ["last_capacity", "same_vehicle"])
@pytest.mark.parametrize("first_outcome", ["commit", "rollback"])
def test_concurrent_booking(
    postgres_booking_context, mode, conflict, first_outcome,
):
    context = postgres_booking_context
    engine = context["engine"]
    first = {
        "customer_id": context["customer_id"],
        "shop_id": context["shop_id"],
        "vehicle_id": context["vehicle_ids"][0],
        "slot_id": context["slot_ids"][0],
    }
    second = {
        **first,
        "vehicle_id": context["vehicle_ids"][
            1 if conflict == "last_capacity" else 0
        ],
        "slot_id": context["slot_ids"][
            0 if conflict == "last_capacity" else 1
        ],
    }
    worker_pids = Queue()

    # Keep the executor outside the holder connection so failures release its
    # transaction before waiting for the worker to finish.
    with ThreadPoolExecutor(max_workers=1) as executor:
        with engine.connect() as holder:
            transaction = holder.begin()
            holder.execute(text("SET LOCAL statement_timeout = '10s'"))
            holder_pid = holder.scalar(text("SELECT pg_backend_pid()"))
            first_id = holder.execute(INSERT_BOOKING, first).scalar_one()
            future = executor.submit(
                _attempt_booking, engine, second, mode, worker_pids,
            )
            worker_pid = worker_pids.get(timeout=5)
            assert worker_pid != holder_pid
            _wait_for_contention(engine, worker_pid, holder_pid, future)
            if first_outcome == "commit":
                transaction.commit()
            else:
                transaction.rollback()
        result = future.result(timeout=15)

    if first_outcome == "rollback":
        assert result[0] == "created", result
        expected = second
        expected_id = result[1]
    else:
        expected = first
        expected_id = first_id
        if mode == "service":
            assert result == (
                "slot_full" if conflict == "last_capacity"
                else "active_appointment_exists",
            )
        elif conflict == "last_capacity":
            assert result == ("database_error", "CR001", None)
        else:
            assert result == (
                "database_error", "23505", "uq_appt_one_active_per_vehicle",
            )

    with engine.connect() as connection:
        appointments = connection.execute(text("""
            SELECT id, vehicle_id, slot_id, status FROM appointment
        """)).mappings().all()
        assert [dict(row) for row in appointments] == [{
            "id": expected_id,
            "vehicle_id": expected["vehicle_id"],
            "slot_id": expected["slot_id"],
            "status": "BOOKED",
        }]
        slots = connection.execute(text("""
            SELECT slot_id, capacity, booked_count, remaining_capacity
            FROM v_slot_availability
        """)).mappings().all()
        assert len(slots) == 2
        for slot in slots:
            booked = int(slot["slot_id"] == expected["slot_id"])
            assert slot["capacity"] == 1
            assert slot["booked_count"] == booked
            assert slot["remaining_capacity"] == 1 - booked
        # A failed or rolled-back insert must not leave an audit event behind.
        audit = connection.execute(text("""
            SELECT entity_id, action FROM audit_log
            WHERE entity_type = 'appointment'
        """)).all()
        assert audit == [(expected_id, "APPOINTMENT_CREATED")]


def _attempt_reschedule(engine, customer_id, appointment_id, slot_id, worker_pids,
                        preload=False):
    try:
        with Session(engine) as session:
            session.execute(text("SET LOCAL statement_timeout = '10s'"))
            session.execute(text("SET LOCAL lock_timeout = '10s'"))
            # Keep a reference to exercise SQLAlchemy's identity map as well.
            appointment = session.get(Appointment, appointment_id) if preload else None
            worker_pids.put(session.scalar(text("SELECT pg_backend_pid()")))
            appointment = service.reschedule_appointment(
                session, customer_id, appointment_id, slot_id,
            )
            return ("rescheduled", appointment.slot_id, appointment.status.value)
    except service.AppointmentNotReschedulableError:
        return ("not_reschedulable",)
    except service.SlotFullError:
        return ("slot_full",)


def _seed_appointment(context):
    with context["engine"].begin() as connection:
        return connection.execute(INSERT_BOOKING, {
            "customer_id": context["customer_id"],
            "shop_id": context["shop_id"],
            "vehicle_id": context["vehicle_ids"][0],
            "slot_id": context["slot_ids"][0],
        }).scalar_one()


def _make_slot_inside_deadline(context):
    with context["engine"].begin() as connection:
        connection.execute(text("""
            UPDATE workshop SET change_deadline_hours = 48 WHERE id = :id
        """), {"id": context["shop_id"]})
        return connection.execute(text("""
            INSERT INTO time_slot
                (shop_id, slot_date, start_time, end_time, capacity)
            VALUES (:shop_id,
                    (now() AT TIME ZONE 'Asia/Tehran')::date + 1,
                    '08:00', '12:00', 1)
            RETURNING id
        """), {"shop_id": context["shop_id"]}).scalar_one()


@pytest.mark.parametrize("first_change", ["cancel", "move_inside_deadline"])
@pytest.mark.parametrize("preload", [False, True])
def test_reschedule_rechecks_appointment_after_concurrent_change(
    postgres_booking_context, first_change, preload,
):
    context = postgres_booking_context
    engine = context["engine"]
    appointment_id = _seed_appointment(context)
    expected_slot = context["slot_ids"][0]
    if first_change == "move_inside_deadline":
        expected_slot = _make_slot_inside_deadline(context)

    worker_pids = Queue()
    with ThreadPoolExecutor(max_workers=1) as executor:
        with engine.begin() as holder:
            holder_pid = holder.scalar(text("SELECT pg_backend_pid()"))
            if first_change == "cancel":
                holder.execute(text("""
                    UPDATE appointment SET status = 'CANCELLED',
                        cancelled_at = now(), cancelled_by = customer_id
                    WHERE id = :id
                """), {"id": appointment_id})
            else:
                holder.execute(text("""
                    UPDATE appointment SET slot_id = :slot_id WHERE id = :id
                """), {"id": appointment_id, "slot_id": expected_slot})
            future = executor.submit(
                _attempt_reschedule, engine, context["customer_id"],
                appointment_id, context["slot_ids"][1], worker_pids, preload,
            )
            _wait_for_contention(
                engine, worker_pids.get(timeout=5), holder_pid, future,
            )
        result = future.result(timeout=15)

    assert result == ("not_reschedulable",)
    with engine.connect() as connection:
        row = connection.execute(text("""
            SELECT slot_id, status FROM appointment WHERE id = :id
        """), {"id": appointment_id}).one()
        assert row == (
            expected_slot, "CANCELLED" if first_change == "cancel" else "BOOKED",
        )
        assert connection.scalar(text("""
            SELECT booked_count FROM v_slot_availability WHERE slot_id = :id
        """), {"id": context["slot_ids"][1]}) == 0
        assert connection.scalar(text("SELECT count(*) FROM audit_log")) == 2


@pytest.mark.parametrize("first_outcome", ["commit", "rollback"])
def test_reschedule_waits_for_destination_capacity(
    postgres_booking_context, first_outcome,
):
    context = postgres_booking_context
    engine = context["engine"]
    appointment_id = _seed_appointment(context)
    old_slot, destination = context["slot_ids"]
    worker_pids = Queue()
    with ThreadPoolExecutor(max_workers=1) as executor:
        with engine.connect() as holder:
            transaction = holder.begin()
            holder_pid = holder.scalar(text("SELECT pg_backend_pid()"))
            holder.execute(INSERT_BOOKING, {
                "customer_id": context["customer_id"],
                "shop_id": context["shop_id"],
                "vehicle_id": context["vehicle_ids"][1],
                "slot_id": destination,
            })
            future = executor.submit(
                _attempt_reschedule, engine, context["customer_id"],
                appointment_id, destination, worker_pids,
            )
            _wait_for_contention(
                engine, worker_pids.get(timeout=5), holder_pid, future,
            )
            if first_outcome == "commit":
                transaction.commit()
            else:
                transaction.rollback()
        result = future.result(timeout=15)

    succeeded = first_outcome == "rollback"
    assert result == (
        ("rescheduled", destination, "BOOKED") if succeeded else ("slot_full",)
    )
    with engine.connect() as connection:
        assert connection.scalar(text("""
            SELECT slot_id FROM appointment WHERE id = :id
        """), {"id": appointment_id}) == (destination if succeeded else old_slot)
        slots = dict(connection.execute(text("""
            SELECT slot_id, remaining_capacity FROM v_slot_availability
        """)).all())
        assert slots == {old_slot: int(succeeded), destination: 0}


@pytest.mark.parametrize("operation", ["reschedule", "cancel"])
def test_appointment_change_rolls_back_sql_update_and_audit_on_commit_failure(
    postgres_booking_context, monkeypatch, operation,
):
    from sqlalchemy.exc import IntegrityError

    context = postgres_booking_context
    engine = context["engine"]
    appointment_id = _seed_appointment(context)
    old_slot, destination = context["slot_ids"]
    with Session(engine) as session:
        def fail_commit():
            session.flush()  # Execute the real UPDATE and its SQL triggers.
            raise IntegrityError("simulated commit failure", {}, RuntimeError())

        monkeypatch.setattr(session, "commit", fail_commit)
        with pytest.raises(IntegrityError, match="simulated commit failure"):
            if operation == "reschedule":
                service.reschedule_appointment(
                    session, context["customer_id"], appointment_id, destination,
                )
            else:
                service.cancel_appointment(
                    session, context["customer_id"], appointment_id, "Test cancel",
                )
        assert not session.in_transaction()

    with engine.connect() as connection:
        assert connection.execute(text("""
            SELECT slot_id, status, cancelled_at, cancelled_by, cancel_reason
            FROM appointment WHERE id = :id
        """), {"id": appointment_id}).one() == (
            old_slot, "BOOKED", None, None, None,
        )
        assert dict(connection.execute(text("""
            SELECT slot_id, remaining_capacity FROM v_slot_availability
        """)).all()) == {old_slot: 0, destination: 1}
        assert connection.scalar(text("SELECT count(*) FROM audit_log")) == 1


def _attempt_cancel(engine, customer_id, appointment_id, worker_pids, preload):
    try:
        with Session(engine) as session:
            session.execute(text("SET LOCAL statement_timeout = '10s'"))
            session.execute(text("SET LOCAL lock_timeout = '10s'"))
            # Retain the instance to verify cached data is refreshed after waiting.
            appointment = session.get(Appointment, appointment_id) if preload else None
            worker_pids.put(session.scalar(text("SELECT pg_backend_pid()")))
            appointment = service.cancel_appointment(
                session, customer_id, appointment_id, "Second cancellation",
            )
            return ("cancelled", appointment.slot_id)
    except service.AppointmentNotCancellableError:
        return ("not_cancellable",)


@pytest.mark.parametrize("first_outcome", ["commit", "rollback"])
@pytest.mark.parametrize("preload", [False, True])
def test_concurrent_cancellation_preserves_first_committed_cancellation(
    postgres_booking_context, first_outcome, preload,
):
    context = postgres_booking_context
    engine = context["engine"]
    appointment_id = _seed_appointment(context)
    old_slot = context["slot_ids"][0]
    worker_pids = Queue()
    with ThreadPoolExecutor(max_workers=1) as executor:
        with engine.connect() as holder:
            transaction = holder.begin()
            holder_pid = holder.scalar(text("SELECT pg_backend_pid()"))
            first_cancelled_at = holder.execute(text("""
                UPDATE appointment SET status = 'CANCELLED',
                    cancelled_at = now(), cancelled_by = customer_id,
                    cancel_reason = 'First cancellation'
                WHERE id = :id RETURNING cancelled_at
            """), {"id": appointment_id}).scalar_one()
            future = executor.submit(
                _attempt_cancel, engine, context["customer_id"], appointment_id,
                worker_pids, preload,
            )
            _wait_for_contention(
                engine, worker_pids.get(timeout=5), holder_pid, future,
            )
            if first_outcome == "commit":
                transaction.commit()
            else:
                transaction.rollback()
        result = future.result(timeout=15)

    first_committed = first_outcome == "commit"
    assert result == (("not_cancellable",) if first_committed else ("cancelled", old_slot))
    with engine.connect() as connection:
        row = connection.execute(text("""
            SELECT status, cancelled_at, cancelled_by, cancel_reason
            FROM appointment WHERE id = :id
        """), {"id": appointment_id}).one()
        assert row.status == "CANCELLED"
        assert row.cancelled_at is not None
        assert row.cancelled_by == context["customer_id"]
        assert row.cancel_reason == (
            "First cancellation" if first_committed else "Second cancellation"
        )
        if first_committed:
            assert row.cancelled_at == first_cancelled_at
        assert connection.scalar(text("""
            SELECT remaining_capacity FROM v_slot_availability WHERE slot_id = :id
        """), {"id": old_slot}) == 1
        assert connection.execute(text("""
            SELECT action FROM audit_log ORDER BY id
        """)).scalars().all() == ["APPOINTMENT_CREATED", "APPOINTMENT_CANCELLED"]


@pytest.mark.parametrize("inside_deadline", [False, True])
@pytest.mark.parametrize("preload", [False, True])
def test_cancellation_checks_deadline_of_concurrently_rescheduled_slot(
    postgres_booking_context, inside_deadline, preload,
):
    context = postgres_booking_context
    engine = context["engine"]
    appointment_id = _seed_appointment(context)
    old_slot = context["slot_ids"][0]
    destination = (
        _make_slot_inside_deadline(context) if inside_deadline
        else context["slot_ids"][1]
    )
    worker_pids = Queue()
    with ThreadPoolExecutor(max_workers=1) as executor:
        with engine.begin() as holder:
            holder_pid = holder.scalar(text("SELECT pg_backend_pid()"))
            holder.execute(text("""
                UPDATE appointment SET slot_id = :slot_id WHERE id = :id
            """), {"id": appointment_id, "slot_id": destination})
            future = executor.submit(
                _attempt_cancel, engine, context["customer_id"], appointment_id,
                worker_pids, preload,
            )
            _wait_for_contention(
                engine, worker_pids.get(timeout=5), holder_pid, future,
            )
        result = future.result(timeout=15)

    assert result == (
        ("not_cancellable",) if inside_deadline else ("cancelled", destination)
    )
    with engine.connect() as connection:
        assert connection.execute(text("""
            SELECT slot_id, status FROM appointment WHERE id = :id
        """), {"id": appointment_id}).one() == (
            destination, "BOOKED" if inside_deadline else "CANCELLED",
        )
        slots = dict(connection.execute(text("""
            SELECT slot_id, remaining_capacity FROM v_slot_availability
        """)).all())
        assert slots[old_slot] == 1
        assert slots[destination] == int(not inside_deadline)
        actions = connection.execute(text("""
            SELECT action FROM audit_log ORDER BY id
        """)).scalars().all()
        assert actions == ["APPOINTMENT_CREATED", "APPOINTMENT_RESCHEDULED"] + (
            [] if inside_deadline else ["APPOINTMENT_CANCELLED"]
        )


def test_cancel_releases_capacity_once_and_allows_rebooking(postgres_booking_context):
    context = postgres_booking_context
    engine = context["engine"]
    appointment_id = _seed_appointment(context)
    old_slot = context["slot_ids"][0]
    with Session(engine) as session:
        service.cancel_appointment(
            session, context["customer_id"], appointment_id, "Original reason",
        )
        replacement = service.create_appointment(
            session, context["customer_id"], context["vehicle_ids"][1], old_slot, None,
        )
        replacement_id = replacement.id
        with pytest.raises(service.AppointmentNotCancellableError):
            service.cancel_appointment(
                session, context["customer_id"], appointment_id, "Repeated reason",
            )
    with engine.connect() as connection:
        assert connection.execute(text("""
            SELECT booked_count, remaining_capacity FROM v_slot_availability
            WHERE slot_id = :id
        """), {"id": old_slot}).one() == (1, 0)
        assert connection.scalar(text("""
            SELECT status FROM appointment WHERE id = :id
        """), {"id": replacement_id}) == "BOOKED"
        assert connection.scalar(text("""
            SELECT cancel_reason FROM appointment WHERE id = :id
        """), {"id": appointment_id}) == "Original reason"


def _attempt_capacity_reduction(engine, slot_id, worker_pids):
    try:
        with engine.begin() as connection:
            connection.execute(text("SET LOCAL statement_timeout = '10s'"))
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            worker_pids.put(connection.scalar(text("SELECT pg_backend_pid()")))
            connection.execute(text("UPDATE time_slot SET capacity = 1 WHERE id = :id"), {
                "id": slot_id,
            })
        return ("updated",)
    except DBAPIError as exc:
        return ("database_error", exc.orig.sqlstate)


@pytest.mark.parametrize("first_writer", ["booking", "capacity"])
@pytest.mark.parametrize("first_outcome", ["commit", "rollback"])
def test_capacity_reduction_serializes_with_booking(
    postgres_booking_context, first_writer, first_outcome,
):
    context = postgres_booking_context
    engine = context["engine"]
    slot_id = context["slot_ids"][0]
    with engine.begin() as connection:
        connection.execute(text("UPDATE time_slot SET capacity = 2 WHERE id = :id"), {
            "id": slot_id,
        })
    _seed_appointment(context)
    second_booking = {
        "customer_id": context["customer_id"], "shop_id": context["shop_id"],
        "vehicle_id": context["vehicle_ids"][1], "slot_id": slot_id,
    }
    worker_pids = Queue()
    with ThreadPoolExecutor(max_workers=1) as executor:
        with engine.connect() as holder:
            transaction = holder.begin()
            holder_pid = holder.scalar(text("SELECT pg_backend_pid()"))
            if first_writer == "booking":
                holder.execute(INSERT_BOOKING, second_booking)
                future = executor.submit(
                    _attempt_capacity_reduction, engine, slot_id, worker_pids,
                )
            else:
                holder.execute(text("UPDATE time_slot SET capacity = 1 WHERE id = :id"), {
                    "id": slot_id,
                })
                future = executor.submit(
                    _attempt_booking, engine, second_booking, "service", worker_pids,
                )
            _wait_for_contention(
                engine, worker_pids.get(timeout=5), holder_pid, future,
            )
            if first_outcome == "commit":
                transaction.commit()
            else:
                transaction.rollback()
        result = future.result(timeout=15)

    if first_writer == "booking":
        assert result == (
            ("database_error", "CR004") if first_outcome == "commit" else ("updated",)
        )
        expected = (2, 2, 0) if first_outcome == "commit" else (1, 1, 0)
    else:
        assert result[0] == ("slot_full" if first_outcome == "commit" else "created")
        expected = (1, 1, 0) if first_outcome == "commit" else (2, 2, 0)
    with engine.connect() as connection:
        assert connection.execute(text("""
            SELECT capacity, booked_count, remaining_capacity
            FROM v_slot_availability WHERE slot_id = :id
        """), {"id": slot_id}).one() == expected
