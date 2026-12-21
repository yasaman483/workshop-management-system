"""Reject new bookings and rescheduling into slots that have already started.

Revision ID: 0005_booking_start_deadline
Revises: 0004_seed_provinces_cities
"""

from alembic import op
import sqlalchemy as sa


revision = "0005_booking_start_deadline"
down_revision = "0004_seed_provinces_cities"
branch_labels = None
depends_on = None


def _guard_function(time_column: str, clock: str, message: str) -> str:
    # These arguments are fixed migration constants, never external input.
    return f"""
CREATE OR REPLACE FUNCTION fn_guard_slot_capacity() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    v_slot   time_slot%ROWTYPE;
    v_booked INT;
BEGIN
    IF NEW.status <> 'BOOKED' THEN
        RETURN NEW;
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.status = 'BOOKED' AND OLD.slot_id = NEW.slot_id THEN
        RETURN NEW;
    END IF;

    SELECT * INTO v_slot FROM time_slot WHERE id = NEW.slot_id FOR UPDATE;

    IF v_slot.status <> 'OPEN' THEN
        RAISE EXCEPTION 'time slot % is blocked', NEW.slot_id USING ERRCODE = 'CR002';
    END IF;
    IF (v_slot.slot_date + v_slot.{time_column}) <= ({clock} AT TIME ZONE 'Asia/Tehran') THEN
        RAISE EXCEPTION 'time slot % {message}', NEW.slot_id USING ERRCODE = 'CR003';
    END IF;

    SELECT count(*) INTO v_booked
      FROM appointment
     WHERE slot_id = NEW.slot_id AND status = 'BOOKED' AND id <> NEW.id;

    IF v_booked >= v_slot.capacity THEN
        RAISE EXCEPTION 'time slot % is full (capacity %)', NEW.slot_id, v_slot.capacity
              USING ERRCODE = 'CR001';
    END IF;
    RETURN NEW;
END $$;
"""


def upgrade() -> None:
    op.execute(sa.text(_guard_function("start_time", "clock_timestamp()", "has already started")))


def downgrade() -> None:
    op.execute(sa.text(_guard_function("end_time", "now()", "is in the past")))
