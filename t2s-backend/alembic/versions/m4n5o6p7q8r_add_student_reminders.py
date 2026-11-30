"""Add durable student reminders and their in-app notification type."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "m4n5o6p7q8r"
down_revision: Union[str, None] = "l3m4n5o6p7q"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.drop_constraint(op.f("ck_notifications_notification_type"), type_="check")
        batch.create_check_constraint(
            op.f("ck_notifications_notification_type"),
            "notification_type IN ('OPPORTUNITY_APPLICATION_RECEIVED', 'OPPORTUNITY_APPLICATION_REVIEWED', 'STUDENT_REMINDER')",
        )
    op.create_table(
        "student_reminders",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("task_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("remind_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timezone", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="PENDING"),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_student_reminders_due", "student_reminders", ["status", "remind_at"])
    op.create_index("ix_student_reminders_user", "student_reminders", ["user_id", "remind_at"])


def downgrade() -> None:
    op.drop_index("ix_student_reminders_user", table_name="student_reminders")
    op.drop_index("ix_student_reminders_due", table_name="student_reminders")
    op.drop_table("student_reminders")
    with op.batch_alter_table("notifications") as batch:
        batch.drop_constraint(op.f("ck_notifications_notification_type"), type_="check")
        batch.create_check_constraint(
            op.f("ck_notifications_notification_type"),
            "notification_type IN ('OPPORTUNITY_APPLICATION_RECEIVED', 'OPPORTUNITY_APPLICATION_REVIEWED')",
        )
