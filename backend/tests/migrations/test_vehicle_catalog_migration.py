import importlib.util
from pathlib import Path

import pytest

from alembic import command
from sqlalchemy import create_engine, text


MIGRATION_PATH = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "0003_seed_vehicle_catalog.py"
)

spec = importlib.util.spec_from_file_location(
    "vehicle_catalog_migration",
    MIGRATION_PATH,
)
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)

CATALOG = migration.CATALOG


def test_catalog_seed_counts_and_contents(db_url, alembic_config):
    command.upgrade(alembic_config, "0003_vehicle_catalog")

    expected_entries = {
        (brand, model, vehicle_type)
        for brand, models in CATALOG.items()
        for model, vehicle_type in models
    }

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            brands = conn.execute(
                text("SELECT name FROM vehicle_brand")
            ).scalars().all()

            actual_entries = {
                (row[0], row[1], row[2])
                for row in conn.execute(text("""
                    SELECT b.name, m.name, m.vehicle_type::text
                    FROM vehicle_model m
                    JOIN vehicle_brand b ON b.id = m.brand_id
                """))
            }

            actual_types = set(conn.execute(
                text("SELECT DISTINCT vehicle_type::text FROM vehicle_model")
            ).scalars())
    finally:
        engine.dispose()

    assert len(brands) == len(CATALOG)
    assert actual_entries == expected_entries
    assert actual_types <= {"CAR", "SUV", "PICKUP"}


def test_catalog_uses_quik_spelling(db_url, alembic_config):
    command.upgrade(alembic_config, "0003_vehicle_catalog")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            names = set(conn.execute(text("""
                SELECT m.name
                FROM vehicle_model m
                JOIN vehicle_brand b ON b.id = m.brand_id
                WHERE b.name = 'Saipa'
            """)).scalars())
    finally:
        engine.dispose()

    assert "Quik" in names
    assert "Quick" not in names


def test_existing_matching_records_are_not_duplicated(
    db_url, alembic_config
):
    engine = create_engine(db_url)
    try:
        with engine.begin() as conn:
            brand_id = conn.execute(text("""
                INSERT INTO vehicle_brand (name)
                VALUES ('Saipa')
                RETURNING id
            """)).scalar_one()

            model_id = conn.execute(text("""
                INSERT INTO vehicle_model (brand_id, name, vehicle_type)
                VALUES (:brand_id, 'Quik', 'CAR')
                RETURNING id
            """), {"brand_id": brand_id}).scalar_one()
    finally:
        engine.dispose()

    command.upgrade(alembic_config, "0003_vehicle_catalog")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            count = conn.execute(text("""
                SELECT count(*)
                FROM vehicle_model
                WHERE brand_id = :brand_id AND name = 'Quik'
            """), {"brand_id": brand_id}).scalar_one()

            registry_count = conn.execute(text("""
                SELECT count(*)
                FROM vehicle_catalog_seed_registry
                WHERE entity_type = 'model' AND record_id = :model_id
            """), {"model_id": model_id}).scalar_one()
    finally:
        engine.dispose()

    assert count == 1
    assert registry_count == 0


def test_existing_model_with_wrong_type_fails_upgrade(
    db_url, alembic_config
):
    engine = create_engine(db_url)
    try:
        with engine.begin() as conn:
            brand_id = conn.execute(text("""
                INSERT INTO vehicle_brand (name)
                VALUES ('Saipa')
                RETURNING id
            """)).scalar_one()

            conn.execute(text("""
                INSERT INTO vehicle_model (brand_id, name, vehicle_type)
                VALUES (:brand_id, 'Quik', 'SUV')
            """), {"brand_id": brand_id})
    finally:
        engine.dispose()

    with pytest.raises(RuntimeError, match="Vehicle catalog conflict"):
        command.upgrade(alembic_config, "0003_vehicle_catalog")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            model_type = conn.execute(text("""
                SELECT vehicle_type::text
                FROM vehicle_model
                WHERE brand_id = (
                    SELECT id FROM vehicle_brand WHERE name = 'Saipa'
                )
                AND name = 'Quik'
            """)).scalar_one()
    finally:
        engine.dispose()

    assert model_type == "SUV"


def test_downgrade_preserves_preexisting_records(db_url, alembic_config):
    engine = create_engine(db_url)
    try:
        with engine.begin() as conn:
            brand_id = conn.execute(text("""
                INSERT INTO vehicle_brand (name)
                VALUES ('Saipa')
                RETURNING id
            """)).scalar_one()

            model_id = conn.execute(text("""
                INSERT INTO vehicle_model (brand_id, name, vehicle_type)
                VALUES (:brand_id, 'Quik', 'CAR')
                RETURNING id
            """), {"brand_id": brand_id}).scalar_one()
    finally:
        engine.dispose()

    command.upgrade(alembic_config, "0003_vehicle_catalog")
    command.downgrade(alembic_config, "0002_seed_specialties")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            brand_count = conn.execute(
                text("SELECT count(*) FROM vehicle_brand WHERE id = :id"),
                {"id": brand_id},
            ).scalar_one()

            model_count = conn.execute(
                text("SELECT count(*) FROM vehicle_model WHERE id = :id"),
                {"id": model_id},
            ).scalar_one()

            total_models = conn.execute(
                text("SELECT count(*) FROM vehicle_model")
            ).scalar_one()
    finally:
        engine.dispose()

    assert brand_count == 1
    assert model_count == 1
    assert total_models == 1


def test_downgrade_fails_if_seeded_model_is_referenced(
    db_url, alembic_config
):
    command.upgrade(alembic_config, "0003_vehicle_catalog")

    engine = create_engine(db_url)
    try:
        with engine.begin() as conn:
            user_id = conn.execute(
                text("INSERT INTO user_account DEFAULT VALUES RETURNING id")
            ).scalar_one()

            model_id = conn.execute(text("""
                SELECT m.id
                FROM vehicle_model m
                JOIN vehicle_brand b ON b.id = m.brand_id
                WHERE b.name = 'Iran Khodro' AND m.name = 'Samand'
            """)).scalar_one()

            conn.execute(text("""
                INSERT INTO vehicle (owner_id, model_id)
                VALUES (:owner_id, :model_id)
            """), {"owner_id": user_id, "model_id": model_id})
    finally:
        engine.dispose()

    with pytest.raises(RuntimeError, match="referenced by existing vehicles"):
        command.downgrade(alembic_config, "0002_seed_specialties")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            registry_count = conn.execute(
                text("SELECT count(*) FROM vehicle_catalog_seed_registry")
            ).scalar_one()

            model_count = conn.execute(
                text("SELECT count(*) FROM vehicle_model")
            ).scalar_one()
    finally:
        engine.dispose()

    assert registry_count > 0
    assert model_count == sum(len(models) for models in CATALOG.values())


def test_upgrade_downgrade_upgrade_works(db_url, alembic_config):
    command.upgrade(alembic_config, "0003_vehicle_catalog")
    command.downgrade(alembic_config, "0002_seed_specialties")
    command.upgrade(alembic_config, "0003_vehicle_catalog")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            brand_count = conn.execute(
                text("SELECT count(*) FROM vehicle_brand")
            ).scalar_one()

            model_count = conn.execute(
                text("SELECT count(*) FROM vehicle_model")
            ).scalar_one()
    finally:
        engine.dispose()

    assert brand_count == len(CATALOG)
    assert model_count == sum(len(models) for models in CATALOG.values())
