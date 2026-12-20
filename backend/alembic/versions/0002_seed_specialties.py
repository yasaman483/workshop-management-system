"""seed fixed workshop specialties

Revision ID: 0002_seed_specialties
Revises: 0001_refresh_token
"""
import sqlalchemy as sa
from alembic import op

revision = "0002_seed_specialties"
down_revision = "0001_refresh_token"
branch_labels = None
depends_on = None

SPECIALTIES = (
    "مکانیکی خودرو",
    "تعمیر موتور خودرو",
    "تعمیر گیربکس",
    "تعمیر کلاچ",
    "جلوبندی‌سازی",
    "تعمیر سیستم ترمز",
    "برق خودرو",
    "تعمیر کولر و بخاری خودرو",
    "صافکاری خودرو",
    "نقاشی خودرو",
    "شاسی‌کشی",
    "تعمیر سپر",
    "شیشه اتومبیل",
    "تزئینات و تودوزی خودرو",
    "لاستیک‌فروشی و پنچرگیری",
    "میزان فرمان و بالانس چرخ",
    "تعویض روغن و سرویس دوره‌ای",
    "باتری‌سازی",
    "تعمیر اگزوز",
    "کارواش و دیتیلینگ خودرو",
)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("specialty"):
        return

    if inspector.has_table("workshop_specialty"):
        bind.execute(
            sa.text(
                "DELETE FROM workshop_specialty "
                "WHERE specialty_id IN (SELECT id FROM specialty WHERE NOT (name = ANY(:names)))"
            ),
            {"names": list(SPECIALTIES)},
        )

    bind.execute(
        sa.text("DELETE FROM specialty WHERE NOT (name = ANY(:names))"),
        {"names": list(SPECIALTIES)},
    )

    for name in SPECIALTIES:
        bind.execute(
            sa.text(
                "INSERT INTO specialty (name, is_active) VALUES (:name, TRUE) "
                "ON CONFLICT (name) DO UPDATE SET is_active = TRUE"
            ),
            {"name": name},
        )


def downgrade() -> None:
    pass
