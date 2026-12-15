"""Add onboarding completion and user company monitors.

Revision ID: b7a3c2d9e104
Revises: 9d3a6f8b2c10
"""
import sqlalchemy as sa
from alembic import op

revision = "b7a3c2d9e104"
down_revision = "9d3a6f8b2c10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "preferences",
        sa.Column(
            "onboarding_completed",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )
    op.create_table(
        "company_monitors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "company_id",
            name="uq_company_monitors_user_company",
        ),
    )
    op.create_index("ix_company_monitors_id", "company_monitors", ["id"])
    op.create_index("ix_company_monitors_user_id", "company_monitors", ["user_id"])
    op.create_index(
        "ix_company_monitors_company_id",
        "company_monitors",
        ["company_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_company_monitors_company_id", table_name="company_monitors")
    op.drop_index("ix_company_monitors_user_id", table_name="company_monitors")
    op.drop_index("ix_company_monitors_id", table_name="company_monitors")
    op.drop_table("company_monitors")
    op.drop_column("preferences", "onboarding_completed")
