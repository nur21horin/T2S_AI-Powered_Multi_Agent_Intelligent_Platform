"""Expand student profiles and reusable portfolio fields."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "r2s3t4u5v6w"
down_revision: Union[str, None] = "q1r2s3t4u5v"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("student_profiles", sa.Column("headline", sa.String(180), nullable=True))
    op.add_column("student_profiles", sa.Column("university", sa.String(180), nullable=True))
    op.add_column("student_profiles", sa.Column("location", sa.String(120), nullable=True))
    op.add_column("student_profiles", sa.Column("profile_picture_url", sa.String(2048), nullable=True))
    op.add_column("student_profiles", sa.Column("cover_image_url", sa.String(2048), nullable=True))
    op.add_column("student_profiles", sa.Column("degree", sa.String(120), nullable=True))
    op.add_column("student_profiles", sa.Column("major", sa.String(120), nullable=True))
    op.add_column("student_profiles", sa.Column("start_year", sa.Integer(), nullable=True))
    op.add_column("student_profiles", sa.Column("career_goals", sa.Text(), nullable=True))
    op.add_column("student_profiles", sa.Column("orcid_url", sa.String(2048), nullable=True))
    op.add_column("student_profiles", sa.Column("google_scholar_url", sa.String(2048), nullable=True))
    for column in (
        "profile_public", "education_public", "cgpa_public", "skills_public",
        "experience_public", "projects_public", "publications_public", "records_public",
    ):
        op.add_column("student_profiles", sa.Column(
            column, sa.Boolean(), nullable=False, server_default=sa.false()
        ))
    op.execute(sa.text(
        "UPDATE student_profiles SET education_public = leaderboard_visible, "
        "cgpa_public = leaderboard_visible, skills_public = leaderboard_visible, "
        "projects_public = leaderboard_visible, records_public = leaderboard_visible"
    ))

    op.add_column("user_skills", sa.Column("category", sa.String(80), nullable=True))
    op.add_column("user_skills", sa.Column(
        "proficiency", sa.String(24), nullable=False, server_default="beginner"
    ))
    op.add_column("user_skills", sa.Column(
        "endorsement_count", sa.Integer(), nullable=False, server_default="0"
    ))

    op.add_column("projects", sa.Column("technologies", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("projects", sa.Column("github_url", sa.String(2048), nullable=True))
    op.add_column("projects", sa.Column("live_demo_url", sa.String(2048), nullable=True))
    op.add_column("projects", sa.Column("image_url", sa.String(2048), nullable=True))
    op.add_column("projects", sa.Column("contributors", sa.JSON(), nullable=False, server_default="[]"))

    op.create_table(
        "student_experiences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("profile_id", sa.Uuid(), nullable=False),
        sa.Column("experience_type", sa.String(32), nullable=False),
        sa.Column("organization", sa.String(160), nullable=False),
        sa.Column("position", sa.String(160), nullable=False),
        sa.Column("employment_type", sa.String(32), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("end_date IS NULL OR end_date >= start_date", name="experience_date_order"),
        sa.ForeignKeyConstraint(["profile_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_student_experiences_profile_dates", "student_experiences", ["profile_id", "start_date"]
    )
    op.create_table(
        "student_publications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("profile_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("research_project", sa.String(240), nullable=True),
        sa.Column("doi", sa.String(180), nullable=True),
        sa.Column("venue", sa.String(200), nullable=True),
        sa.Column("published_at", sa.Date(), nullable=True),
        sa.Column("url", sa.String(2048), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["profile_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("profile_id", "doi", name="uq_student_publications_profile_doi"),
    )
    op.create_index(
        "ix_student_publications_profile_date", "student_publications", ["profile_id", "published_at"]
    )

    op.add_column("student_portfolio_records", sa.Column("issuing_organization", sa.String(160), nullable=True))
    op.add_column("student_portfolio_records", sa.Column("credential_url", sa.String(2048), nullable=True))
    with op.batch_alter_table("student_portfolio_records") as batch_op:
        batch_op.drop_constraint("valid_record_type", type_="check")
        batch_op.create_check_constraint(
            "valid_record_type",
            "record_type IN ('ACHIEVEMENT', 'COURSE', 'ACTIVITY', 'CERTIFICATION')",
        )


def downgrade() -> None:
    with op.batch_alter_table("student_portfolio_records") as batch_op:
        batch_op.drop_constraint("valid_record_type", type_="check")
        batch_op.create_check_constraint(
            "valid_record_type", "record_type IN ('ACHIEVEMENT', 'COURSE', 'ACTIVITY')"
        )
    op.drop_column("student_portfolio_records", "credential_url")
    op.drop_column("student_portfolio_records", "issuing_organization")
    op.drop_index("ix_student_publications_profile_date", table_name="student_publications")
    op.drop_table("student_publications")
    op.drop_index("ix_student_experiences_profile_dates", table_name="student_experiences")
    op.drop_table("student_experiences")
    op.drop_column("projects", "contributors")
    op.drop_column("projects", "image_url")
    op.drop_column("projects", "live_demo_url")
    op.drop_column("projects", "github_url")
    op.drop_column("projects", "technologies")
    op.drop_column("user_skills", "endorsement_count")
    op.drop_column("user_skills", "proficiency")
    op.drop_column("user_skills", "category")
    for column in (
        "records_public", "publications_public", "projects_public", "experience_public",
        "skills_public", "cgpa_public", "education_public", "profile_public",
        "career_goals", "start_year", "major", "degree", "cover_image_url",
        "google_scholar_url", "orcid_url",
        "profile_picture_url", "location", "university", "headline",
    ):
        op.drop_column("student_profiles", column)