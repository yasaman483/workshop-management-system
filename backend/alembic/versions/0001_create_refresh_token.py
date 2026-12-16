"""create refresh_token table

Revision ID: 0001_refresh_token
Revises:
Create Date: 2026-11-18
"""
import sqlalchemy as sa
from alembic import op

revision = "0001_refresh_token"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "refresh_token",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("jti", sa.String(32), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user_account.id"], name="fk_refresh_token_user", ondelete="CASCADE"
        ),
        sa.UniqueConstraint("jti", name="uq_refresh_token_jti"),
    )
    op.create_index("idx_refresh_token_user", "refresh_token", ["user_id"])


def downgrade() -> None:
    op.drop_index("idx_refresh_token_user", table_name="refresh_token")
    op.drop_table("refresh_token")