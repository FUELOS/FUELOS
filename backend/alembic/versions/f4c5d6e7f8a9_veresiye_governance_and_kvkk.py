"""Veresiye governance (maker-checker, overdue terms, active plate uniqueness) and KVKK compliance."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "f4c5d6e7f8a9"
down_revision = "f3b4c5d6e7f8"
branch_labels = None
depends_on = None


def upgrade():
    # 1. credit_drivers KVKK alanları
    op.add_column(
        "credit_drivers",
        sa.Column("kvkk_consent_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "credit_drivers",
        sa.Column("kvkk_consent_version", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "credit_drivers",
        sa.Column("anonymized_at", sa.DateTime(timezone=True), nullable=True),
    )

    # 2. credit_customers vade, KVKK alanları ve aktif plaka benzersizliği
    op.add_column(
        "credit_customers",
        sa.Column("payment_term_days", sa.Integer(), nullable=True),
    )
    op.add_column(
        "credit_customers",
        sa.Column("kvkk_consent_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "credit_customers",
        sa.Column("kvkk_consent_version", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "credit_customers",
        sa.Column("anonymized_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        "ck_credit_customers_term",
        "credit_customers",
        "payment_term_days IS NULL OR (payment_term_days >= 1 AND payment_term_days <= 365)",
    )
    op.execute(
        """
        UPDATE credit_companies
        SET credit_limit = COALESCE(credit_limit, 50000.00),
            payment_term_days = COALESCE(payment_term_days, 30)
        WHERE credit_limit IS NULL OR payment_term_days IS NULL
        """
    )
    op.execute(
        """
        UPDATE credit_customers
        SET credit_limit = COALESCE(credit_limit, 5000.00),
            payment_term_days = COALESCE(payment_term_days, 30)
        WHERE credit_limit IS NULL OR payment_term_days IS NULL
        """
    )
    # Varsa aynı istasyonda mükerrer aktif müşteri plakalarında eski kayıtların plakasını temizle
    op.execute(
        """
        WITH ranked AS (
            SELECT id,
                   ROW_NUMBER() OVER (
                       PARTITION BY station_id, plate
                       ORDER BY updated_at DESC, created_at DESC, id DESC
                   ) AS rn
            FROM credit_customers
            WHERE is_active IS TRUE AND plate IS NOT NULL
        )
        UPDATE credit_customers c
        SET plate = NULL
        FROM ranked r
        WHERE c.id = r.id AND r.rn > 1
        """
    )
    op.create_index(
        "uq_credit_customers_station_active_plate",
        "credit_customers",
        ["station_id", "plate"],
        unique=True,
        postgresql_where=sa.text("is_active AND plate IS NOT NULL"),
    )

    # 3. credit_payments çift onay (maker-checker) alanları
    op.add_column(
        "credit_payments",
        sa.Column(
            "approval_status",
            sa.String(length=20),
            server_default="approved",
            nullable=False,
        ),
    )
    op.add_column(
        "credit_payments",
        sa.Column(
            "approved_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "credit_payments",
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        "ck_credit_payments_approval_status",
        "credit_payments",
        "approval_status IN ('approved', 'pending_approval', 'rejected')",
    )

    # 4. credit_access_logs (KVKK ve belge erişim denetim izi)
    op.create_table(
        "credit_access_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "station_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("stations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("user_email", sa.String(length=255), nullable=True),
        sa.Column("user_role", sa.String(length=32), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("detail", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_credit_access_logs_station_id", "credit_access_logs", ["station_id"])
    op.create_index("ix_credit_access_logs_user_id", "credit_access_logs", ["user_id"])
    op.create_index("ix_credit_access_logs_action", "credit_access_logs", ["action"])
    op.create_index(
        "ix_credit_access_logs_station_time",
        "credit_access_logs",
        ["station_id", "created_at"],
    )


def downgrade():
    op.drop_index("ix_credit_access_logs_station_time", table_name="credit_access_logs")
    op.drop_index("ix_credit_access_logs_action", table_name="credit_access_logs")
    op.drop_index("ix_credit_access_logs_user_id", table_name="credit_access_logs")
    op.drop_index("ix_credit_access_logs_station_id", table_name="credit_access_logs")
    op.drop_table("credit_access_logs")

    op.drop_constraint("ck_credit_payments_approval_status", "credit_payments", type_="check")
    op.drop_column("credit_payments", "approved_at")
    op.drop_column("credit_payments", "approved_by")
    op.drop_column("credit_payments", "approval_status")

    op.drop_index("uq_credit_customers_station_active_plate", table_name="credit_customers")
    op.drop_constraint("ck_credit_customers_term", "credit_customers", type_="check")
    op.drop_column("credit_customers", "anonymized_at")
    op.drop_column("credit_customers", "kvkk_consent_version")
    op.drop_column("credit_customers", "kvkk_consent_at")
    op.drop_column("credit_customers", "payment_term_days")

    op.drop_column("credit_drivers", "anonymized_at")
    op.drop_column("credit_drivers", "kvkk_consent_version")
    op.drop_column("credit_drivers", "kvkk_consent_at")
