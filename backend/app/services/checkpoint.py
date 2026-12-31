import json
from datetime import datetime, timezone

from typing import Optional

from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.checkpoint import AuthorityLogState, SignedCheckpoint
from app.models.record import GovernmentRecord
from app.services.crypto import (
    DEV_KEY_FILE,
    get_public_key_hex,
    sha256_hex,
    verify_digest_signature,
)
from app.services.key_manager import LocalDevKeyProvider
from app.services.merkle import compute_merkle_root

DEFAULT_LOG_ID = "bharat-trust-log-authority-v1"


def get_active_log_id(db: Session) -> str:
    """Return the active Authority log_id (trust epoch), defaulting to DEFAULT_LOG_ID."""
    state = db.query(AuthorityLogState).filter(AuthorityLogState.id == 1).first()
    return state.active_log_id if state else DEFAULT_LOG_ID


def set_active_log_id(db: Session, log_id: str) -> None:
    """Persist a new active Authority log_id (trust epoch)."""
    state = db.query(AuthorityLogState).filter(AuthorityLogState.id == 1).first()
    if state:
        state.active_log_id = log_id
        state.updated_at = datetime.now(timezone.utc)
    else:
        db.add(AuthorityLogState(id=1, active_log_id=log_id))
    db.commit()


def canonical_checkpoint_payload(
    log_id: str,
    checkpoint_seq: int,
    tree_size: int,
    merkle_root: str,
    timestamp: str,
) -> str:
    """Build deterministic JSON representation for signing a Merkle checkpoint."""
    payload = {
        "log_id": log_id,
        "checkpoint_seq": checkpoint_seq,
        "tree_size": tree_size,
        "merkle_root": merkle_root,
        "timestamp": timestamp,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def verify_checkpoint_signature(
    log_id: str,
    checkpoint_seq: int,
    tree_size: int,
    merkle_root: str,
    timestamp: str,
    checkpoint_hash: str,
    signature_hex: str,
    public_key_hex: str,
) -> bool:
    """Verify canonical checkpoint hash and Ed25519 signature."""
    expected_hash = sha256_hex(
        canonical_checkpoint_payload(
            log_id=log_id,
            checkpoint_seq=checkpoint_seq,
            tree_size=tree_size,
            merkle_root=merkle_root,
            timestamp=timestamp,
        )
    )
    if expected_hash != checkpoint_hash:
        return False
    return verify_digest_signature(checkpoint_hash, signature_hex, public_key_hex)


def get_trusted_authority_public_keys() -> set[str]:
    """Active Authority key plus any rotated keys held by the key provider."""
    trusted = {get_public_key_hex()}
    settings = get_settings()
    provider = LocalDevKeyProvider(
        role="AUTHORITY",
        keystore_path=DEV_KEY_FILE.parent / ".dev_authority_keystore.json",
        legacy_single_key_path=DEV_KEY_FILE,
        env_private_key_hex=settings.ED25519_PRIVATE_KEY_HEX,
        app_env=settings.APP_ENV,
    ) if settings.ED25519_PRIVATE_KEY_HEX or settings.APP_ENV != "production" else None
    if provider is not None:
        trusted.update(k.public_key_hex for k in provider.list_public_keys())
    return trusted


def validate_checkpoint(
    cp: SignedCheckpoint,
    record_hashes: list[str],
    active_log_id: str,
    trusted_keys: set[str],
) -> Optional[str]:
    """
    Return None if the checkpoint can be trusted, else the reason it cannot.
    The Merkle root is only compared for the active log epoch, because records
    from an older epoch are no longer in this log.
    """
    if cp.public_key_hex not in trusted_keys:
        return "signed with an untrusted public key"
    if not verify_checkpoint_signature(
        log_id=cp.log_id,
        checkpoint_seq=cp.checkpoint_seq,
        tree_size=cp.tree_size,
        merkle_root=cp.merkle_root,
        timestamp=cp.timestamp,
        checkpoint_hash=cp.checkpoint_hash,
        signature_hex=cp.signature_hex,
        public_key_hex=cp.public_key_hex,
    ):
        return "hash or signature does not match the stored fields"
    if cp.log_id == active_log_id:
        if cp.tree_size > len(record_hashes):
            return "covers more records than the log contains"
        if compute_merkle_root(record_hashes[: cp.tree_size]) != cp.merkle_root:
            return "Merkle root does not match the records"
    return None


def issue_signed_checkpoint(db: Session, log_id: Optional[str] = None) -> SignedCheckpoint:
    """Create and sign a new monotonically sequenced Merkle Tree checkpoint."""
    effective_log_id = log_id or get_active_log_id(db)
    hashes = [
        row[0]
        for row in db.query(GovernmentRecord.document_hash)
        .order_by(asc(GovernmentRecord.log_index))
        .all()
    ]
    tree_size = len(hashes)
    merkle_root = compute_merkle_root(hashes)

    latest_cp = db.query(SignedCheckpoint).order_by(desc(SignedCheckpoint.checkpoint_seq)).first()
    next_seq = (latest_cp.checkpoint_seq + 1) if latest_cp else 1
    timestamp = datetime.now(timezone.utc).isoformat()

    cp_hash = sha256_hex(
        canonical_checkpoint_payload(
            log_id=effective_log_id,
            checkpoint_seq=next_seq,
            tree_size=tree_size,
            merkle_root=merkle_root,
            timestamp=timestamp,
        )
    )
    settings = get_settings()
    provider = LocalDevKeyProvider(
        role="AUTHORITY",
        keystore_path=DEV_KEY_FILE.parent / ".dev_authority_keystore.json",
        legacy_single_key_path=DEV_KEY_FILE,
        env_private_key_hex=settings.ED25519_PRIVATE_KEY_HEX,
        app_env=settings.APP_ENV,
    )
    sig_hex, pub_hex, key_id = provider.sign_digest(cp_hash)

    cp = SignedCheckpoint(
        log_id=effective_log_id,
        checkpoint_seq=next_seq,
        tree_size=tree_size,
        merkle_root=merkle_root,
        timestamp=timestamp,
        checkpoint_hash=cp_hash,
        signature_hex=sig_hex,
        public_key_hex=pub_hex,
        signing_key_id=key_id,
    )
    db.add(cp)
    db.commit()
    db.refresh(cp)
    return cp
