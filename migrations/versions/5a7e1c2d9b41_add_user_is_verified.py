"""add user is_verified column

Revision ID: 5a7e1c2d9b41
Revises: 7076ccc73087
Create Date: 2026-12-04
"""
from alembic import op
import sqlalchemy as sa


revision = "5a7e1c2d9b41"
down_revision = "7076ccc73087"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("users")}
    if "is_verified" not in columns:
        op.add_column(
            "users",
            sa.Column(
                "is_verified",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )


def downgrade() -> None:
    op.drop_column("users", "is_verified")
