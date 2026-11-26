from sqlalchemy import text
from sqlalchemy.orm import Session


REQUIRED_TABLES = (
    "workshop",
    "specialty",
    "workshop_specialty",
    "workshop_working_day",
    "workshop_slot_template",
    "workshop_holiday",
    "time_slot",
)


def test_database_select_one(db: Session) -> None:
    value = db.execute(text("SELECT 1")).scalar_one()
    assert value == 1


def test_required_tables_exist(db: Session) -> None:
    rows = db.execute(
        text(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_name = ANY(:tables)
            """
        ),
        {"tables": list(REQUIRED_TABLES)},
    ).scalars().all()

    assert set(rows) == set(REQUIRED_TABLES)


def test_seed_workshop_inserts_row(db: Session, seed_workshop: int) -> None:
    shop_id = seed_workshop

    assert shop_id is not None

    name = db.execute(
        text("SELECT name FROM workshop WHERE id = :shop_id"),
        {"shop_id": shop_id},
    ).scalar_one()

    assert name == "تعمیرگاه تست"
