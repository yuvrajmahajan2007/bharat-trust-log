"""Add monitor_alerts table for automatic integrity & witness monitoring.

Revision ID: 0006_add_monitor_alerts
Revises: 0005_add_holder_token_hash
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_add_monitor_alerts"
down_revision = "0005_add_holder_token_hash"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "monitor_alerts",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("alert_type", sa.String(64), nullable=False),
        sa.Column("affected_target", sa.String(128), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False, server_default="HIGH"),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="OPEN"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_monitor_alerts_alert_type", "monitor_alerts", ["alert_type"], unique=False)
    op.create_index("ix_monitor_alerts_affected_target", "monitor_alerts", ["affected_target"], unique=False)
    op.create_index("ix_monitor_alerts_status", "monitor_alerts", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_monitor_alerts_status", table_name="monitor_alerts")
    op.drop_index("ix_monitor_alerts_affected_target", table_name="monitor_alerts")
    op.drop_index("ix_monitor_alerts_alert_type", table_name="monitor_alerts")
    op.drop_table("monitor_alerts")
