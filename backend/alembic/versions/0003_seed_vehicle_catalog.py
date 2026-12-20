"""seed initial vehicle brands and models

Revision ID: 0003_vehicle_catalog
Revises: 0002_seed_specialties
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import bindparam, text

revision = "0003_vehicle_catalog"
down_revision = "0002_seed_specialties"
branch_labels = None
depends_on = None


CATALOG = {
    "Iran Khodro": [
        ("Samand", "CAR"), ("Soren", "CAR"), ("Dena", "CAR"),
        ("Runna", "CAR"), ("Tara", "CAR"), ("Reera", "SUV"),
        ("Arisun", "PICKUP"),
    ],
    "Saipa": [
        ("Pride", "CAR"), ("Tiba", "CAR"), ("Saina", "CAR"),
        ("Quik", "CAR"), ("Shahin", "CAR"), ("Atlas", "CAR"),
        ("Sahand", "CAR"), ("151", "PICKUP"),
    ],
    "Peugeot": [
        ("206", "CAR"), ("207", "CAR"), ("405", "CAR"),
        ("Pars", "CAR"), ("2008", "SUV"),
    ],
    "Zamyad": [
        ("Z24", "PICKUP"), ("Padra", "PICKUP"), ("Karoon", "PICKUP"),
    ],
    "Renault": [
        ("Logan", "CAR"), ("Sandero", "CAR"), ("Megane", "CAR"),
        ("Captur", "SUV"), ("Koleos", "SUV"),
    ],
    "Mazda": [("2", "CAR"), ("3", "CAR"), ("CX-30", "SUV")],
    "Haima": [("S5", "SUV"), ("S7", "SUV"), ("8S", "SUV")],
    "MVM": [
        ("110", "CAR"), ("315", "CAR"), ("X22", "SUV"),
        ("X33", "SUV"), ("X55", "SUV"),
    ],
    "Fownix": [
        ("Arrizo 5", "CAR"), ("Arrizo 6", "CAR"),
        ("Tiggo 7", "SUV"), ("Tiggo 8", "SUV"), ("FX", "SUV"),
    ],
    "Xtrim": [("LX", "SUV"), ("TXL", "SUV"), ("VX", "SUV")],
    "KMC": [
        ("J4", "CAR"), ("J7", "CAR"), ("A5", "SUV"),
        ("X5", "SUV"), ("T8", "PICKUP"), ("T9", "PICKUP"),
    ],
    "JAC": [("S3", "SUV"), ("S5", "SUV")],
    "Bahman": [
        ("Respect", "CAR"), ("Fidelity", "SUV"), ("Dignity", "SUV"),
        ("Capra", "PICKUP"), ("Karra", "PICKUP"),
    ],
    "Lamari": [("Eama", "SUV"), ("Echo", "SUV")],
    "FMC": [("T5", "SUV"), ("511", "CAR")],
    "Changan": [
        ("CS35", "SUV"), ("CS55", "SUV"), ("Eado", "CAR"),
    ],
    "Toyota": [
        ("Corolla", "CAR"), ("Camry", "CAR"), ("Yaris", "CAR"),
        ("RAV4", "SUV"), ("Prado", "SUV"), ("Hilux", "PICKUP"),
    ],
    "Hyundai": [
        ("Elantra", "CAR"), ("Sonata", "CAR"), ("Accent", "CAR"),
        ("Tucson", "SUV"), ("Santa Fe", "SUV"),
    ],
    "Kia": [
        ("Cerato", "CAR"), ("Optima", "CAR"), ("Picanto", "CAR"),
        ("Sportage", "SUV"), ("Sorento", "SUV"),
    ],
    "Nissan": [
        ("Maxima", "CAR"), ("Teana", "CAR"), ("Juke", "SUV"),
        ("Qashqai", "SUV"), ("Navara", "PICKUP"),
    ],
    "Suzuki": [
        ("Vitara", "SUV"), ("Grand Vitara", "SUV"),
        ("Baleno", "CAR"), ("Ciaz", "CAR"),
    ],
    "Mitsubishi": [
        ("Lancer", "CAR"), ("Outlander", "SUV"),
        ("ASX", "SUV"), ("Pajero", "SUV"),
    ],
    "Honda": [
        ("Civic", "CAR"), ("Accord", "CAR"),
        ("CR-V", "SUV"), ("HR-V", "SUV"),
    ],
    "Volkswagen": [
        ("Passat", "CAR"), ("Tiguan", "SUV"), ("Golf", "CAR"),
    ],
    "Lexus": [
        ("IS", "CAR"), ("ES", "CAR"), ("RX", "SUV"),
        ("NX", "SUV"), ("LX", "SUV"),
    ],
    "BMW": [
        ("1 Series", "CAR"), ("3 Series", "CAR"),
        ("5 Series", "CAR"), ("X3", "SUV"), ("X5", "SUV"),
    ],
    "Mercedes-Benz": [
        ("C-Class", "CAR"), ("E-Class", "CAR"), ("S-Class", "CAR"),
        ("GLA", "SUV"), ("GLC", "SUV"),
    ],
}


def upgrade() -> None:
    conn = op.get_bind()

    op.create_table(
        "vehicle_catalog_seed_registry",
        sa.Column("entity_type", sa.String(16), nullable=False),
        sa.Column("record_id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint(
            "entity_type", "record_id",
            name="pk_vehicle_catalog_seed_registry",
        ),
    )

    for brand_name, models in CATALOG.items():
        inserted_brand_id = conn.execute(
            text("""
                INSERT INTO vehicle_brand (name)
                VALUES (:name)
                ON CONFLICT (name) DO NOTHING
                RETURNING id
            """),
            {"name": brand_name},
        ).scalar_one_or_none()

        if inserted_brand_id is None:
            brand_id = conn.execute(
                text("SELECT id FROM vehicle_brand WHERE name = :name"),
                {"name": brand_name},
            ).scalar_one()
        else:
            brand_id = inserted_brand_id
            conn.execute(
                text("""
                    INSERT INTO vehicle_catalog_seed_registry
                        (entity_type, record_id)
                    VALUES ('brand', :record_id)
                """),
                {"record_id": brand_id},
            )

        for model_name, vehicle_type in models:
            model_id = conn.execute(
                text("""
                    INSERT INTO vehicle_model
                        (brand_id, name, vehicle_type)
                    VALUES
                        (:brand_id, :name, CAST(:vehicle_type AS vehicle_type))
                    ON CONFLICT (brand_id, name) DO NOTHING
                    RETURNING id
                """),
                {
                    "brand_id": brand_id,
                    "name": model_name,
                    "vehicle_type": vehicle_type,
                },
            ).scalar_one_or_none()

            if model_id is None:
                existing_model = conn.execute(
                    text("""
                        SELECT id, vehicle_type::text
                        FROM vehicle_model
                        WHERE brand_id = :brand_id AND name = :name
                    """),
                    {"brand_id": brand_id, "name": model_name},
                ).one()

                model_id, existing_type = existing_model

                if existing_type != vehicle_type:
                    raise RuntimeError(
                        f"Vehicle catalog conflict for "
                        f"{brand_name} {model_name}: "
                        f"database has type {existing_type}, "
                        f"catalog expects {vehicle_type}."
                    )
            else:
                conn.execute(
                    text("""
                        INSERT INTO vehicle_catalog_seed_registry
                            (entity_type, record_id)
                        VALUES ('model', :record_id)
                    """),
                    {"record_id": model_id},
                )


def downgrade() -> None:
    conn = op.get_bind()

    model_ids = conn.execute(
        text("""
            SELECT record_id
            FROM vehicle_catalog_seed_registry
            WHERE entity_type = 'model'
        """)
    ).scalars().all()

    brand_ids = conn.execute(
        text("""
            SELECT record_id
            FROM vehicle_catalog_seed_registry
            WHERE entity_type = 'brand'
        """)
    ).scalars().all()

    if model_ids:
        find_references = text(
            "SELECT id FROM vehicle WHERE model_id IN :ids"
        ).bindparams(bindparam("ids", expanding=True))

        references = conn.execute(
            find_references, {"ids": model_ids}
        ).first()

        if references:
            raise RuntimeError(
                "Cannot downgrade vehicle catalog: seeded models "
                "are referenced by existing vehicles."
            )

        delete_models = text(
            "DELETE FROM vehicle_model WHERE id IN :ids"
        ).bindparams(bindparam("ids", expanding=True))

        conn.execute(delete_models, {"ids": model_ids})

    if brand_ids:
        find_remaining_models = text(
            "SELECT id FROM vehicle_model WHERE brand_id IN :ids"
        ).bindparams(bindparam("ids", expanding=True))

        remaining = conn.execute(
            find_remaining_models, {"ids": brand_ids}
        ).first()

        if remaining:
            raise RuntimeError(
                "Cannot downgrade vehicle catalog: seeded brands "
                "still have models not owned by this migration."
            )

        delete_brands = text(
            "DELETE FROM vehicle_brand WHERE id IN :ids"
        ).bindparams(bindparam("ids", expanding=True))

        conn.execute(delete_brands, {"ids": brand_ids})

    op.drop_table("vehicle_catalog_seed_registry")
