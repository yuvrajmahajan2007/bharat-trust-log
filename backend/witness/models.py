from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class WitnessBase(DeclarativeBase):
    """Separate SQLAlchemy declarative base for the independent witness database."""


class WitnessedCheckpoint(WitnessBase):
    """Independently verified and persisted checkpoint stored by the witness."""

    __tablename__ = "witnessed_checkpoints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    log_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    checkpoint_seq: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    tree_size: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    merkle_root: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[str] = mapped_column(String(64), nullable=False)
    checkpoint_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    signature_hex: Mapped[str] = mapped_column(String(128), nullable=False)
    public_key_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    consistency_mode: Mapped[str] = mapped_column(String(64), nullable=False)
    accepted_at_iso: Mapped[str] = mapped_column(String(64), nullable=False)
    receipt_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    witness_signature_hex: Mapped[str] = mapped_column(String(128), nullable=False)
    witness_public_key_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class WitnessAlert(WitnessBase):
    """Security alerts recorded by the independent witness upon rejecting invalid or forked checkpoints."""

    __tablename__ = "witness_alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(64), nullable=False)
    log_id: Mapped[str] = mapped_column(String(128), nullable=False)
    checkpoint_seq: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tree_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    merkle_root: Mapped[str | None] = mapped_column(String(64), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class WitnessUsedNonce(WitnessBase):
    """Persistent store of used HMAC authentication nonces for replay protection."""

    __tablename__ = "witness_used_nonces"

    nonce: Mapped[str] = mapped_column(String(128), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
