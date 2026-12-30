"""Add nullable claimed_issue_date column to government_records.

Revision ID: 0004_add_claimed_issue_date
Revises: 0003_add_commitment_salt
Create Date: 2026-12-30
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_add_claimed_issue_date"
down_revision = "0003_add_commitment_salt"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "government_records",
        sa.Column("claimed_issue_date", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    with op.batch_alter_table("government_records") as batch_op:
        batch_op.drop_column("claimed_issue_date")
