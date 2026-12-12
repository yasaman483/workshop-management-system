import os

import pytest
from sqlalchemy import text


pytestmark = pytest.mark.skipif(
    not os.getenv("POSTGRES_TEST_SERVER_URL"),
    reason="PostgreSQL test server is not configured",
)


def test_booking_database_loads_real_schema(db_session):
    assert db_session.bind.dialect.name == "postgresql"

    triggers = set(
        db_session.execute(
            text("""
                SELECT tgname
                FROM pg_trigger
                WHERE tgrelid = 'appointment'::regclass
                  AND NOT tgisinternal
            """)
        ).scalars()
    )

    assert {
        "trg_appointment_capacity",
        "trg_appointment_audit",
        "trg_appointment_updated_at",
    } <= triggers

    indexes = set(
        db_session.execute(
            text("""
                SELECT indexname
                FROM pg_indexes
                WHERE schemaname = 'public'
                  AND tablename = 'appointment'
            """)
        ).scalars()
    )

    assert "uq_appt_one_active_per_vehicle" in indexes

    db_session.execute(
        text("SELECT * FROM v_slot_availability LIMIT 1")
    ).all()