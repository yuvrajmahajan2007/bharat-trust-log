from datetime import date, datetime, timezone
import secrets
from typing import Optional
from uuid import uuid4

from sqlalchemy import Date, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class GovernmentRecord(Base):
    """Immutable government record anchored in the transparency log."""

    __tablename__ = "government_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    record_number: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    log_index: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    department: Mapped[str] = mapped_column(String(150), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    issued_by: Mapped[str] = mapped_column(String(150), nullable=False)
    recipient_name: Mapped[str] = mapped_column(String(150), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")

    document_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    commitment_salt: Mapped[str] = mapped_column(
        String(64), nullable=False, default=lambda: secrets.token_hex(32)
    )
    holder_token_hash: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    previous_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    merkle_root_at_issue: Mapped[str] = mapped_column(String(64), nullable=False)
    signature_hex: Mapped[str] = mapped_column(String(128), nullable=False)
    public_key_hex: Mapped[str] = mapped_column(String(64), nullable=False)

    record_action: Mapped[str] = mapped_column(String(32), default="ISSUED", nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    parent_record_number: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    claimed_issue_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    status: Mapped[str] = mapped_column(String(32), default="VERIFIED", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AuditEvent(Base):
    """Append-only audit trail for record issuances and verification checks."""

    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    event_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    record_id: Mapped[str] = mapped_column(String(36), index=True, nullable=True)
    record_number: Mapped[str] = mapped_column(String(64), index=True, nullable=True)
    actor: Mapped[str] = mapped_column(String(150), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    merkle_root: Mapped[str] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
