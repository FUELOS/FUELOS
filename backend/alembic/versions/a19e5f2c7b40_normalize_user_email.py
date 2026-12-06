"""Normalize account email and enforce case-insensitive uniqueness."""

from alembic import op
import sqlalchemy as sa


revision = "a19e5f2c7b40"
down_revision = "f4c5d6e7f8a9"
branch_labels = None
depends_on = None

NORMALIZED_EMAIL = r'''lower(btrim(email, E' \t\n\r\f\013') COLLATE "und-x-icu")'''


def upgrade():
    op.execute("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE")
    op.execute(f"""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM users
                GROUP BY {NORMALIZED_EMAIL} HAVING count(*) > 1
            ) THEN
                RAISE EXCEPTION 'User email normalization collision. Resolve duplicate accounts before retrying.';
            END IF;
        END
        $$
    """)
    op.execute(f"UPDATE users SET email = {NORMALIZED_EMAIL} WHERE email <> {NORMALIZED_EMAIL}")
    op.create_index("uq_users_normalized_email", "users", [sa.text(NORMALIZED_EMAIL)], unique=True)


def downgrade():
    # Canonical email values cannot be reversed to their original spelling.
    op.drop_index("uq_users_normalized_email", table_name="users")
