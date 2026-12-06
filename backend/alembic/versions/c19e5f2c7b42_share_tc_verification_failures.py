"""Share T.C. verification limits across application workers."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY


revision = "c19e5f2c7b42"
down_revision = "b19e5f2c7b41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tc_verification_failures",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("timestamps", ARRAY(sa.DateTime(timezone=True)), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("tc_verification_failures")
