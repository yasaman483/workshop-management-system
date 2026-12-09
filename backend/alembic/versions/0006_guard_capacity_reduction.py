"""Prevent slot capacity from falling below its active booking count.

Revision ID: 0006_guard_capacity_reduction
Revises: 0005_booking_start_deadline
"""

from alembic import op
import sqlalchemy as sa


revision = "0006_guard_capacity_reduction"
down_revision = "0005_booking_start_deadline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(sa.text("""
        CREATE OR REPLACE FUNCTION fn_guard_capacity_reduction() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            v_booked INT;
        BEGIN
            SELECT count(*) INTO v_booked
              FROM appointment
             WHERE slot_id = OLD.id AND status = 'BOOKED';

            IF NEW.capacity < v_booked THEN
                RAISE EXCEPTION 'time slot % has % bookings; capacity cannot be reduced to %',
                    OLD.id, v_booked, NEW.capacity USING ERRCODE = 'CR004';
            END IF;
            RETURN NEW;
        END $$;
    """))
    op.execute(sa.text("""
        CREATE OR REPLACE TRIGGER trg_slot_capacity_reduction
            BEFORE UPDATE OF capacity ON time_slot
            FOR EACH ROW
            WHEN (NEW.capacity > 0 AND NEW.capacity < OLD.capacity)
            EXECUTE FUNCTION fn_guard_capacity_reduction()
    """))


def downgrade() -> None:
    op.execute("DROP TRIGGER trg_slot_capacity_reduction ON time_slot")
    op.execute("DROP FUNCTION fn_guard_capacity_reduction()")
