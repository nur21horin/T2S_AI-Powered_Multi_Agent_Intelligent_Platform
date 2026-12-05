"""Persist learning resources and their associated skills."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "o6p7q8r9s0t"
down_revision: Union[str, None] = "n5o6p7q8r9s"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    uuid = sa.Uuid(as_uuid=True)
    op.create_table(
        "learning_resources",
        sa.Column("id", uuid, primary_key=True),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("url", sa.String(2048), nullable=False, unique=True),
        sa.Column("difficulty", sa.String(16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "difficulty IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED')",
            name="valid_difficulty",
        ),
    )
    op.create_index("ix_learning_resources_title", "learning_resources", ["title"])
    op.create_table(
        "resource_skills",
        sa.Column("resource_id", uuid, nullable=False),
        sa.Column("skill_id", uuid, nullable=False),
        sa.ForeignKeyConstraint(
            ["resource_id"], ["learning_resources.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("resource_id", "skill_id"),
    )
    op.create_index("ix_resource_skills_skill_id", "resource_skills", ["skill_id"])


def downgrade() -> None:
    op.drop_index("ix_resource_skills_skill_id", table_name="resource_skills")
    op.drop_table("resource_skills")
    op.drop_index("ix_learning_resources_title", table_name="learning_resources")
    op.drop_table("learning_resources")
