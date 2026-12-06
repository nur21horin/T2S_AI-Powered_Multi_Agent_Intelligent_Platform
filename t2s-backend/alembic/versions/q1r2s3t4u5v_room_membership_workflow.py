"""Complete public/private technical room membership workflow."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "q1r2s3t4u5v"
down_revision: Union[str, None] = "p1q2r3s4t5u"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("technical_rooms") as batch:
        batch.add_column(
            sa.Column("discoverable", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch.create_index(
            "ix_technical_rooms_visibility_discoverable",
            ["visibility", "discoverable", "is_archived"],
        )

    with op.batch_alter_table("room_memberships") as batch:
        batch.drop_constraint("membership_role", type_="check")
        batch.create_check_constraint(
            "membership_role",
            "role IN ('OWNER', 'ADMIN', 'MODERATOR', 'MEMBER')",
        )


def downgrade() -> None:
    op.execute(
        "UPDATE room_memberships SET role = 'MEMBER' "
        "WHERE role IN ('ADMIN', 'MODERATOR')"
    )
    with op.batch_alter_table("room_memberships") as batch:
        batch.drop_constraint("membership_role", type_="check")
        batch.create_check_constraint(
            "membership_role",
            "role IN ('OWNER', 'MEMBER')",
        )

    with op.batch_alter_table("technical_rooms") as batch:
        batch.drop_index("ix_technical_rooms_visibility_discoverable")
        batch.drop_column("discoverable")
