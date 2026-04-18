"""Initial schema

Revision ID: 001
Create Date: 2024-01-01
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON, UUID

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "candidate_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.String(64), nullable=False, index=True),
        sa.Column("name", sa.String(255)),
        sa.Column("email", sa.String(255)),
        sa.Column("phone", sa.String(50)),
        sa.Column("location", sa.String(255)),
        sa.Column("linkedin", sa.String(512)),
        sa.Column("github", sa.String(512)),
        sa.Column("summary", sa.Text),
        sa.Column("skills", JSON, default=list),
        sa.Column("experience", JSON, default=list),
        sa.Column("education", JSON, default=list),
        sa.Column("certifications", JSON, default=list),
        sa.Column("projects", JSON, default=list),
        sa.Column("years_of_experience", sa.Integer, default=0),
        sa.Column("raw_text", sa.Text),
        sa.Column("file_path", sa.String(512)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        "jobs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("job_id", sa.String(255), unique=True, nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("company", sa.String(255)),
        sa.Column("location", sa.String(255)),
        sa.Column("description", sa.Text),
        sa.Column("url", sa.String(1024)),
        sa.Column("platform", sa.String(64)),
        sa.Column("salary_min", sa.Integer),
        sa.Column("salary_max", sa.Integer),
        sa.Column("job_type", sa.String(64), default="full-time"),
        sa.Column("remote", sa.Boolean, default=False),
        sa.Column("skills_required", JSON, default=list),
        sa.Column("posted_date", sa.String(64)),
        sa.Column("match_score", sa.Float),
        sa.Column("discovered_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_jobs_match_score", "jobs", ["match_score"])

    op.create_table(
        "applications",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("job_id", sa.String(255), unique=True, nullable=False),
        sa.Column("company", sa.String(255)),
        sa.Column("title", sa.String(255)),
        sa.Column("platform", sa.String(64)),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now()),
        sa.Column("resume_version", sa.String(512)),
        sa.Column("cover_letter_path", sa.String(512)),
        sa.Column("match_score", sa.Float),
        sa.Column("status", sa.String(64), default="applied"),
        sa.Column("notes", sa.Text),
        sa.Column("ats_score", sa.Integer),
    )
    op.create_index("ix_applications_status", "applications", ["status"])

    op.create_table(
        "pipeline_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(64), default="running"),
        sa.Column("jobs_discovered", sa.Integer, default=0),
        sa.Column("jobs_matched", sa.Integer, default=0),
        sa.Column("applications_submitted", sa.Integer, default=0),
        sa.Column("error_log", JSON, default=list),
        sa.Column("config", JSON, default=dict),
    )


def downgrade() -> None:
    op.drop_table("pipeline_runs")
    op.drop_table("applications")
    op.drop_table("jobs")
    op.drop_table("candidate_profiles")
