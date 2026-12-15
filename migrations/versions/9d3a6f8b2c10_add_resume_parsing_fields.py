"""add resume parsed text and extracted skills

Revision ID: 9d3a6f8b2c10
Revises: 6b1d9e3c4a72
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "9d3a6f8b2c10"
down_revision = "6b1d9e3c4a72"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("resumes")}
    if "parsed_text" not in columns:
        op.add_column("resumes", sa.Column("parsed_text", sa.Text(), nullable=True))
    if "extracted_skills" not in columns:
        op.add_column(
            "resumes",
            sa.Column(
                "extracted_skills",
                postgresql.JSONB(),
                nullable=False,
                server_default=sa.text("'[]'::jsonb"),
            ),
        )


def downgrade() -> None:
    op.drop_column("resumes", "extracted_skills")
    op.drop_column("resumes", "parsed_text")
