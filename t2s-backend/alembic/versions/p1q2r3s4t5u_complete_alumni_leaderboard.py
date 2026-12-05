"""Complete alumni workspace and student leaderboard persistence."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "p1q2r3s4t5u"
down_revision: Union[str, None] = "o6p7q8r9s0t"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    uuid = sa.Uuid(as_uuid=True)
    with op.batch_alter_table("student_profiles") as batch:
        batch.add_column(sa.Column("graduation_year", sa.Integer()))
        batch.add_column(sa.Column("cgpa", sa.Numeric(4, 2)))
        batch.add_column(
            sa.Column("leaderboard_visible", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
        batch.create_check_constraint(
            "cgpa_range", "cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 4)"
        )

    with op.batch_alter_table("alumni_profiles") as batch:
        batch.add_column(sa.Column("experience_years", sa.Integer()))
        batch.add_column(sa.Column("linkedin_url", sa.String(2048)))
        batch.add_column(sa.Column("github_url", sa.String(2048)))
        batch.create_check_constraint(
            "experience_years_range",
            "experience_years IS NULL OR (experience_years >= 0 AND experience_years <= 80)",
        )

    op.create_table(
        "student_portfolio_records",
        sa.Column("id", uuid, primary_key=True),
        sa.Column("user_id", uuid, nullable=False),
        sa.Column("record_type", sa.String(24), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("source", sa.String(160)),
        sa.Column("status", sa.String(80)),
        sa.Column("occurred_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "record_type IN ('ACHIEVEMENT', 'COURSE', 'ACTIVITY')",
            name="valid_record_type",
        ),
        sa.UniqueConstraint("user_id", "record_type", "title", name="uq_student_record_user_type_title"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_student_portfolio_records_user_type",
        "student_portfolio_records",
        ["user_id", "record_type"],
    )

    guidance_topic = sa.Enum(
        "CAREER_ADVICE",
        "INTERVIEW_PREPARATION",
        "CV_GUIDANCE",
        "PORTFOLIO_GUIDANCE",
        name="career_guidance_topic",
        native_enum=False,
        create_constraint=True,
    )
    guidance_status = sa.Enum(
        "DRAFT",
        "PUBLISHED",
        name="career_guidance_status",
        native_enum=False,
        create_constraint=True,
    )
    op.create_table(
        "career_guidance",
        sa.Column("id", uuid, primary_key=True),
        sa.Column("alumni_id", uuid, nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("topic", guidance_topic, nullable=False),
        sa.Column("status", guidance_status, nullable=False, server_default="DRAFT"),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("length(trim(title)) > 0", name="title_nonempty"),
        sa.CheckConstraint("length(trim(content)) > 0", name="content_nonempty"),
        sa.ForeignKeyConstraint(["alumni_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_career_guidance_status_topic", "career_guidance", ["status", "topic"])

    mentorship_status = sa.Enum(
        "PENDING",
        "ACCEPTED",
        "REJECTED",
        "CANCELLED",
        name="mentorship_status",
        native_enum=False,
        create_constraint=True,
    )
    op.create_table(
        "mentorship_requests",
        sa.Column("id", uuid, primary_key=True),
        sa.Column("student_id", uuid, nullable=False),
        sa.Column("alumni_id", uuid, nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("response", sa.Text()),
        sa.Column("status", mentorship_status, nullable=False, server_default="PENDING"),
        sa.Column("responded_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("length(trim(message)) > 0", name="message_nonempty"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["alumni_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_mentorship_requests_alumni_status",
        "mentorship_requests",
        ["alumni_id", "status", "created_at"],
    )
    op.create_index(
        "ix_mentorship_requests_pending_pair",
        "mentorship_requests",
        ["student_id", "alumni_id"],
        unique=True,
        sqlite_where=sa.text("status = 'PENDING'"),
        postgresql_where=sa.text("status = 'PENDING'"),
    )


def downgrade() -> None:
    op.drop_index("ix_mentorship_requests_pending_pair", table_name="mentorship_requests")
    op.drop_index("ix_mentorship_requests_alumni_status", table_name="mentorship_requests")
    op.drop_table("mentorship_requests")
    op.drop_index("ix_career_guidance_status_topic", table_name="career_guidance")
    op.drop_table("career_guidance")
    op.drop_index("ix_student_portfolio_records_user_type", table_name="student_portfolio_records")
    op.drop_table("student_portfolio_records")
    with op.batch_alter_table("alumni_profiles") as batch:
        batch.drop_constraint("experience_years_range", type_="check")
        batch.drop_column("github_url")
        batch.drop_column("linkedin_url")
        batch.drop_column("experience_years")
    with op.batch_alter_table("student_profiles") as batch:
        batch.drop_constraint("cgpa_range", type_="check")
        batch.drop_column("leaderboard_visible")
        batch.drop_column("cgpa")
        batch.drop_column("graduation_year")
