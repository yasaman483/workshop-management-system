from sqlalchemy import inspect, text


def test_postgres_reviews_schema_is_created(postgres_engine):
    inspector = inspect(postgres_engine)

    assert {"user_account", "workshop", "appointment", "review", "review_report"} <= set(
        inspector.get_table_names()
    )

    with postgres_engine.connect() as connection:
        triggers = connection.execute(text("""
            SELECT tgname
            FROM pg_trigger
            WHERE NOT tgisinternal
        """)).scalars().all()

        views = inspector.get_view_names()

    assert {
        "trg_review_guard",
        "trg_review_updated_at",
        "trg_report_hide_review",
    } <= set(triggers)

    assert "v_shop_rating" in views


import pytest
from sqlalchemy.exc import DBAPIError


def _seed_review_data(connection, appointment_status="ATTENDED"):
    connection.execute(text("""
        INSERT INTO user_account (id) OVERRIDING SYSTEM VALUE VALUES (1), (2), (3)
    """))
    connection.execute(text("""
        INSERT INTO workshop (id, manager_id) OVERRIDING SYSTEM VALUE VALUES (10, 2)
    """))
    connection.execute(
        text("""
            INSERT INTO appointment (id, customer_id, shop_id, status) OVERRIDING SYSTEM VALUE
            VALUES (100, 1, 10, :status)
        """),
        {"status": appointment_status},
    )


def test_postgres_rejects_review_for_unattended_appointment(postgres_engine):
    with pytest.raises(DBAPIError) as exc_info:
        with postgres_engine.begin() as connection:
            _seed_review_data(connection, "BOOKED")
            connection.execute(text("""
                INSERT INTO review
                    (appointment_id, reviewer_id, target_type, rating)
                VALUES (100, 1, 'SHOP', 5)
            """))

    assert exc_info.value.orig.sqlstate == "CR010"


def test_postgres_rejects_review_from_wrong_customer(postgres_engine):
    with pytest.raises(DBAPIError) as exc_info:
        with postgres_engine.begin() as connection:
            _seed_review_data(connection)
            connection.execute(text("""
                INSERT INTO review
                    (appointment_id, reviewer_id, target_type, rating)
                VALUES (100, 3, 'SHOP', 5)
            """))

    assert exc_info.value.orig.sqlstate == "CR010"



def test_postgres_hides_review_when_report_is_upheld(postgres_engine):
    with postgres_engine.begin() as connection:
        _seed_review_data(connection)

        review_id = connection.execute(text("""
            INSERT INTO review
                (appointment_id, reviewer_id, target_type, rating)
            VALUES (100, 1, 'SHOP', 5)
            RETURNING id
        """)).scalar_one()

        connection.execute(
            text("""
                INSERT INTO review_report (review_id, reporter_id, reason)
                VALUES (:review_id, 3, 'Inappropriate content')
            """),
            {"review_id": review_id},
        )

        connection.execute(
            text("""
                UPDATE review_report
                SET status = 'UPHELD',
                    resolved_by = 2,
                    resolved_at = now()
                WHERE review_id = :review_id AND reporter_id = 3
            """),
            {"review_id": review_id},
        )

        is_hidden = connection.execute(
            text("SELECT is_hidden FROM review WHERE id = :review_id"),
            {"review_id": review_id},
        ).scalar_one()

    assert is_hidden is True
