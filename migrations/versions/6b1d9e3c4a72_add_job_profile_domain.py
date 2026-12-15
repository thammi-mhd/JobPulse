"""add profiles preferences companies sources jobs matches notifications and skills

Revision ID: 6b1d9e3c4a72
Revises: 2a4e8c7d1f55
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "6b1d9e3c4a72"
down_revision = "2a4e8c7d1f55"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())

    if "companies" not in tables:
        op.create_table(
            "companies", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(150), nullable=False, unique=True),
            sa.Column("website", sa.String(500)),
            sa.Column("description", sa.Text()),
            sa.Column("logo_url", sa.String(500)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_companies_id", "companies", ["id"])

    if "job_sources" not in tables:
        op.create_table(
            "job_sources", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
            sa.Column("provider", sa.String(30), nullable=False),
            sa.Column("board_identifier", sa.String(255), nullable=False),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("last_synced_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_job_sources_id", "job_sources", ["id"])
        op.create_index("ix_job_sources_company_id", "job_sources", ["company_id"])

    if "skills" not in tables:
        op.create_table(
            "skills", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(100), nullable=False, unique=True),
        )
        op.create_index("ix_skills_id", "skills", ["id"])

    if "profiles" not in tables:
        op.create_table(
            "profiles", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
            sa.Column("headline", sa.String(255)),
            sa.Column("summary", sa.Text()),
            sa.Column("location", sa.String(255)),
            sa.Column("years_experience", sa.Integer()),
            sa.Column("website", sa.String(500)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_profiles_id", "profiles", ["id"])
        op.create_index("ix_profiles_user_id", "profiles", ["user_id"])

    if "preferences" not in tables:
        op.create_table(
            "preferences", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
            sa.Column("desired_roles", postgresql.ARRAY(sa.String(255)), nullable=False, server_default="{}"),
            sa.Column("locations", postgresql.ARRAY(sa.String(255)), nullable=False, server_default="{}"),
            sa.Column("employment_types", postgresql.ARRAY(sa.String(100)), nullable=False, server_default="{}"),
            sa.Column("minimum_salary", sa.Integer()),
            sa.Column("remote_only", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_preferences_id", "preferences", ["id"])
        op.create_index("ix_preferences_user_id", "preferences", ["user_id"])

    if "jobs" not in tables:
        op.create_table(
            "jobs", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("source_id", sa.Integer(), sa.ForeignKey("job_sources.id", ondelete="CASCADE"), nullable=False),
            sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
            sa.Column("external_id", sa.String(255), nullable=False),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("location", sa.String(255)),
            sa.Column("employment_type", sa.String(100)),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("url", sa.String(1000), nullable=False),
            sa.Column("posted_at", sa.DateTime(timezone=True)),
            sa.Column("expires_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("source_id", "external_id", name="uq_jobs_source_external"),
        )
        op.create_index("ix_jobs_id", "jobs", ["id"])
        op.create_index("ix_jobs_source_id", "jobs", ["source_id"])
        op.create_index("ix_jobs_company_id", "jobs", ["company_id"])

    if "saved_jobs" not in tables:
        op.create_table(
            "saved_jobs", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("job_id", sa.Integer(), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("user_id", "job_id", name="uq_saved_jobs_user_job"),
        )
        op.create_index("ix_saved_jobs_id", "saved_jobs", ["id"])
        op.create_index("ix_saved_jobs_user_id", "saved_jobs", ["user_id"])
        op.create_index("ix_saved_jobs_job_id", "saved_jobs", ["job_id"])

    if "matches" not in tables:
        op.create_table(
            "matches", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("job_id", sa.Integer(), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("score", sa.Numeric(5, 2), nullable=False),
            sa.Column("explanation", postgresql.JSONB(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("user_id", "job_id", name="uq_matches_user_job"),
        )
        op.create_index("ix_matches_id", "matches", ["id"])
        op.create_index("ix_matches_user_id", "matches", ["user_id"])
        op.create_index("ix_matches_job_id", "matches", ["job_id"])

    if "notifications" not in tables:
        op.create_table(
            "notifications", sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("is_read", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_notifications_id", "notifications", ["id"])
        op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
