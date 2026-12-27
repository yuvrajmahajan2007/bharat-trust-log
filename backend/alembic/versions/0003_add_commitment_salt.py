"""Add non-nullable per-record commitment_salt to government_records.

Revision ID: 0003_add_commitment_salt
Revises: 0002_rfc9162_authority_root
Create Date: 2026-12-22
"""
import secrets
from alembic import op
import sqlalchemy as sa

revision = "0003_add_commitment_salt"
down_revision = "0002_rfc9162_authority_root"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "government_records",
        sa.Column("commitment_salt", sa.String(64), nullable=True),
    )

    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id FROM government_records WHERE commitment_salt IS NULL")).fetchall()
    for (rec_id,) in rows:
        conn.execute(
            sa.text("UPDATE government_records SET commitment_salt = :salt WHERE id = :id"),
            {"salt": secrets.token_hex(32), "id": rec_id},
        )

    with op.batch_alter_table("government_records") as batch_op:
        batch_op.alter_column(
            "commitment_salt",
            existing_type=sa.String(64),
            nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("government_records") as batch_op:
        batch_op.drop_column("commitment_salt")
