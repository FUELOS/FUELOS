"""Store login attempt limits across API workers."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "b19e5f2c7b41"
down_revision = "a19e5f2c7b40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "login_attempts",
        sa.Column("bucket", sa.String(66), primary_key=True),
        sa.Column("attempt_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.clock_timestamp(), nullable=False),
    )
    op.create_index("ix_login_attempts_expiry", "login_attempts", ["created_at"])


def downgrade() -> None:
    op.drop_table("login_attempts")
