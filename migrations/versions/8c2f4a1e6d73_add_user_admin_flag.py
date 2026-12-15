"""add user admin flag

Revision ID: 8c2f4a1e6d73
Revises: 5a7e1c2d9b41
"""
from alembic import op
import sqlalchemy as sa


revision = "8c2f4a1e6d73"
down_revision = "5a7e1c2d9b41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("users")}
    if "is_admin" not in columns:
        op.add_column(
            "users",
            sa.Column(
                "is_admin",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )


def downgrade() -> None:
    op.drop_column("users", "is_admin")
