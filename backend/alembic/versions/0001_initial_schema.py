"""Initial Authority schema for PostgreSQL and SQLite.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-18
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "government_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("record_number", sa.String(64), nullable=False, unique=True),
        sa.Column("log_index", sa.Integer(), nullable=False, unique=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("department", sa.String(150), nullable=False),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("issued_by", sa.String(150), nullable=False),
        sa.Column("recipient_name", sa.String(150), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=False),
        sa.Column("document_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("previous_hash", sa.String(64), nullable=False),
        sa.Column("merkle_root_at_issue", sa.String(64), nullable=False),
        sa.Column("signature_hex", sa.String(128), nullable=False),
        sa.Column("public_key_hex", sa.String(64), nullable=False),
        sa.Column("record_action", sa.String(32), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parent_record_number", sa.String(64), nullable=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_government_records_record_number", "government_records", ["record_number"])
    op.create_index("ix_government_records_log_index", "government_records", ["log_index"])
    op.create_index("ix_government_records_department", "government_records", ["department"])

    op.create_table(
        "audit_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("record_id", sa.String(36), nullable=True),
        sa.Column("record_number", sa.String(64), nullable=True),
        sa.Column("actor", sa.String(150), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("merkle_root", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "signed_checkpoints",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("log_id", sa.String(128), nullable=False),
        sa.Column("checkpoint_seq", sa.Integer(), nullable=False, unique=True),
        sa.Column("tree_size", sa.Integer(), nullable=False),
        sa.Column("merkle_root", sa.String(64), nullable=False),
        sa.Column("timestamp", sa.String(64), nullable=False),
        sa.Column("checkpoint_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("signature_hex", sa.String(128), nullable=False),
        sa.Column("public_key_hex", sa.String(64), nullable=False),
        sa.Column("signing_key_id", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "witness_delivery_queue",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("checkpoint_seq", sa.Integer(), nullable=False, unique=True),
        sa.Column("log_id", sa.String(128), nullable=False),
        sa.Column("tree_size", sa.Integer(), nullable=False),
        sa.Column("merkle_root", sa.String(64), nullable=False),
        sa.Column("timestamp", sa.String(64), nullable=False),
        sa.Column("checkpoint_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("signature_hex", sa.String(128), nullable=False),
        sa.Column("public_key_hex", sa.String(64), nullable=False),
        sa.Column("leaf_hashes_json", sa.Text(), nullable=False),
        sa.Column("delivery_status", sa.String(24), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("next_retry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("witnessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "authority_log_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("active_log_id", sa.String(128), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("username", sa.String(100), nullable=False, unique=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("department", sa.String(150), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("password_hash", sa.String(256), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("auth_sessions")
    op.drop_table("users")
    op.drop_table("authority_log_state")
    op.drop_table("witness_delivery_queue")
    op.drop_table("signed_checkpoints")
    op.drop_table("audit_events")
    op.drop_table("government_records")
