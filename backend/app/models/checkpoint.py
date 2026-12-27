from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class SignedCheckpoint(Base):
    """Authority-signed Merkle Tree Head (checkpoint) for external witnessing."""

    __tablename__ = "signed_checkpoints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    log_id: Mapped[str] = mapped_column(String(128), nullable=False)
    checkpoint_seq: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    tree_size: Mapped[int] = mapped_column(Integer, nullable=False)
    merkle_root: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[str] = mapped_column(String(64), nullable=False)
    checkpoint_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    signature_hex: Mapped[str] = mapped_column(String(128), nullable=False)
    public_key_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    signing_key_id: Mapped[str] = mapped_column(String(64), default="auth-ed25519-v1", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class WitnessDeliveryQueue(Base):
    """Persistent queue tracking authority checkpoints awaiting or completing witness delivery."""

    __tablename__ = "witness_delivery_queue"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    checkpoint_seq: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    log_id: Mapped[str] = mapped_column(String(128), nullable=False)
    tree_size: Mapped[int] = mapped_column(Integer, nullable=False)
    merkle_root: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[str] = mapped_column(String(64), nullable=False)
    checkpoint_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    signature_hex: Mapped[str] = mapped_column(String(128), nullable=False)
    public_key_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    leaf_hashes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")

    delivery_status: Mapped[str] = mapped_column(String(24), index=True, default="PENDING", nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    witnessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AuthorityLogState(Base):
    """Stores the active log_id (trust epoch) for the Authority node."""

    __tablename__ = "authority_log_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    active_log_id: Mapped[str] = mapped_column(String(128), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
