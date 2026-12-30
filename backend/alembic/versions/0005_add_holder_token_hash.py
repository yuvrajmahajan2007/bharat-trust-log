"""Add nullable holder_token_hash column to government_records.

Revision ID: 0005_add_holder_token_hash
Revises: 0004_add_claimed_issue_date
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_add_holder_token_hash"
down_revision = "0004_add_claimed_issue_date"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "government_records",
        sa.Column("holder_token_hash", sa.String(64), nullable=True),
    )
    op.create_index(
        "ix_government_records_holder_token_hash",
        "government_records",
        ["holder_token_hash"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_government_records_holder_token_hash", table_name="government_records")
    with op.batch_alter_table("government_records") as batch_op:
        batch_op.drop_column("holder_token_hash")
