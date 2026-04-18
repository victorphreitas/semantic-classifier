"""Add anomaly_scores table; make classification_feedback.submitted_by nullable

Revision ID: 0002
Revises: 0001
Create Date: 2026-04-18
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # anomaly_scores — written by nightly APScheduler batch, read by /api/insights/weekly
    op.create_table(
        "anomaly_scores",
        sa.Column("id",               postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id",        postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_code",    sa.String(255), nullable=False),
        sa.Column("week_start",       sa.Date, nullable=False),
        sa.Column("computed_at",      sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("z_score",          sa.Numeric(8, 4), nullable=False),
        sa.Column("percent_increase", sa.Numeric(8, 4), nullable=False),
        sa.Column("vol_7d",           sa.Integer, nullable=False),
        sa.Column("vol_28d_daily",    sa.Numeric(10, 4), nullable=False),
        sa.Column("is_alertable",     sa.Boolean, nullable=False, server_default="false"),
        sa.Column("action_sentence",  sa.Text, nullable=True),
        sa.Column("alert_sent_at",    sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["tenant_id"], ["organizations.id"], ondelete="CASCADE"),
    )
    op.create_index("idx_anomaly_tenant_id", "anomaly_scores", ["tenant_id"])
    op.create_index(
        "idx_anomaly_tenant_category_week",
        "anomaly_scores",
        ["tenant_id", "category_code", "week_start"],
    )

    # Make submitted_by nullable so dashboard can record anonymous feedback
    op.alter_column(
        "classification_feedback",
        "submitted_by",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "classification_feedback",
        "submitted_by",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False,
    )
    op.drop_index("idx_anomaly_tenant_category_week", "anomaly_scores")
    op.drop_index("idx_anomaly_tenant_id", "anomaly_scores")
    op.drop_table("anomaly_scores")
