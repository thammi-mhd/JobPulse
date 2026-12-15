"""Add user-preferred skills.

Revision ID: c3e8f91a2d46
Revises: b7a3c2d9e104
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "c3e8f91a2d46"
down_revision = "b7a3c2d9e104"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "preferences",
        sa.Column(
            "skills",
            postgresql.ARRAY(sa.String(length=100)),
            server_default="{}",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("preferences", "skills")
