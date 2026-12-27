import os
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.services.checkpoint import verify_checkpoint_signature
from app.services.merkle import (
    compute_merkle_root,
    compute_rfc9162_root,
    verify_rfc9162_consistency_proof,
)
from witness.crypto import get_trusted_authority_public_key_hex, sign_witness_receipt
from witness.models import WitnessAlert, WitnessedCheckpoint


class CheckpointSubmission(BaseModel):
    log_id: str
    checkpoint_seq: int = Field(..., ge=1)
    tree_size: int = Field(..., ge=0)
    merkle_root: str = Field(..., min_length=64, max_length=64)
    timestamp: str
    checkpoint_hash: str = Field(..., min_length=64, max_length=64)
    signature_hex: str = Field(..., min_length=128, max_length=128)
    public_key_hex: str = Field(..., min_length=64, max_length=64)
    leaf_hashes: Optional[List[str]] = None
    rfc9162_root: Optional[str] = Field(default=None, min_length=64, max_length=64)
    prior_tree_size: Optional[int] = Field(default=None, ge=0)
    prior_rfc9162_root: Optional[str] = Field(default=None, min_length=64, max_length=64)
    consistency_proof: Optional[List[str]] = None


def _record_alert(
    db: Session,
    severity: str,
    alert_type: str,
    sub: CheckpointSubmission,
    message: str,
) -> None:
    db.add(
        WitnessAlert(
            severity=severity,
            alert_type=alert_type,
            log_id=sub.log_id,
            checkpoint_seq=sub.checkpoint_seq,
            tree_size=sub.tree_size,
            merkle_root=sub.merkle_root,
            message=message,
        )
    )
    db.commit()


def process_checkpoint_submission(
    db: Session,
    sub: CheckpointSubmission,
    trusted_authority_pub_hex: Optional[str] = None,
) -> WitnessedCheckpoint:
    """
    Verify and persist an authority-signed checkpoint in the independent witness database.
    Enforces trusted authority public key, Ed25519 signature validity, monotonic sequence &
    tree_size, no conflicting roots, and signs a witness acceptance receipt.
    """
    expected_auth_pub = trusted_authority_pub_hex or get_trusted_authority_public_key_hex()
    if os.getenv("WITNESS_ENV", "development") == "production" and not expected_auth_pub:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="TRUSTED_AUTHORITY_PUBLIC_KEY_HEX must be configured in production.",
        )
    if expected_auth_pub and sub.public_key_hex != expected_auth_pub:
        msg = f"Untrusted authority public key on checkpoint seq {sub.checkpoint_seq}."
        _record_alert(db, "HIGH", "UNTRUSTED_AUTHORITY_KEY", sub, msg)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=msg)

    # 1. Verify Ed25519 signature & canonical hash
    if not verify_checkpoint_signature(
        log_id=sub.log_id,
        checkpoint_seq=sub.checkpoint_seq,
        tree_size=sub.tree_size,
        merkle_root=sub.merkle_root,
        timestamp=sub.timestamp,
        checkpoint_hash=sub.checkpoint_hash,
        signature_hex=sub.signature_hex,
        public_key_hex=sub.public_key_hex,
    ):
        msg = f"Invalid Ed25519 signature or canonical hash on checkpoint seq {sub.checkpoint_seq}."
        _record_alert(db, "HIGH", "INVALID_CHECKPOINT_SIGNATURE", sub, msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    # Idempotent return if exact same checkpoint_hash was already witnessed
    existing_exact = (
        db.query(WitnessedCheckpoint)
        .filter(WitnessedCheckpoint.checkpoint_hash == sub.checkpoint_hash)
        .first()
    )
    if existing_exact:
        return existing_exact

    latest = (
        db.query(WitnessedCheckpoint)
        .filter(WitnessedCheckpoint.log_id == sub.log_id)
        .order_by(desc(WitnessedCheckpoint.checkpoint_seq))
        .first()
    )

    if latest:
        # 2. Reject lower or conflicting checkpoint sequence
        if sub.checkpoint_seq < latest.checkpoint_seq:
            msg = (
                f"Rejected checkpoint seq {sub.checkpoint_seq}: lower than latest witnessed "
                f"seq {latest.checkpoint_seq}."
            )
            _record_alert(db, "HIGH", "LOWER_CHECKPOINT_SEQUENCE", sub, msg)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

        if sub.checkpoint_seq == latest.checkpoint_seq:
            msg = (
                f"Conflicting checkpoint at seq {sub.checkpoint_seq} "
                f"(split-view / equivocation attempt)."
            )
            _record_alert(db, "HIGH", "SPLIT_VIEW_OR_CONFLICTING_CHECKPOINT", sub, msg)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

        # 3. Reject lower tree_size (rollback)
        if sub.tree_size < latest.tree_size:
            msg = (
                f"Rollback rejected: checkpoint tree_size {sub.tree_size} is smaller than "
                f"latest witnessed tree_size {latest.tree_size}."
            )
            _record_alert(db, "HIGH", "ROLLBACK_LOWER_TREE_SIZE", sub, msg)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

    # 4. Reject conflicting Merkle root for any already witnessed tree_size
    same_size = (
        db.query(WitnessedCheckpoint)
        .filter(
            (WitnessedCheckpoint.log_id == sub.log_id)
            & (WitnessedCheckpoint.tree_size == sub.tree_size)
        )
        .first()
    )
    if same_size and same_size.merkle_root != sub.merkle_root:
        msg = (
            f"Conflicting Merkle root for tree_size {sub.tree_size}: "
            f"witnessed {same_size.merkle_root[:12]}... vs submitted {sub.merkle_root[:12]}..."
        )
        _record_alert(db, "HIGH", "CONFLICTING_MERKLE_ROOT", sub, msg)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

    # 5. Consistency check against prior witnessed checkpoints (unified RFC 9162 root)
    consistency_mode = "MONOTONIC_METADATA_ONLY"
    if sub.rfc9162_root is not None and sub.rfc9162_root != sub.merkle_root:
        msg = "Submitted rfc9162_root does not match unified checkpoint merkle_root."
        _record_alert(db, "HIGH", "INCONSISTENT_RFC9162_ROOT", sub, msg)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

    if sub.leaf_hashes is not None:
        if len(sub.leaf_hashes) != sub.tree_size:
            msg = f"leaf_hashes length ({len(sub.leaf_hashes)}) != tree_size ({sub.tree_size})."
            _record_alert(db, "HIGH", "INCONSISTENT_LEAF_COUNT", sub, msg)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

        if compute_merkle_root(sub.leaf_hashes) != sub.merkle_root:
            msg = "Submitted leaf_hashes do not match submitted merkle_root."
            _record_alert(db, "HIGH", "INCONSISTENT_MERKLE_ROOT", sub, msg)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

        prior_checkpoints = (
            db.query(WitnessedCheckpoint)
            .filter(WitnessedCheckpoint.log_id == sub.log_id)
            .all()
        )
        for prior in prior_checkpoints:
            if prior.tree_size <= sub.tree_size:
                prefix_root = compute_merkle_root(sub.leaf_hashes[: prior.tree_size])
                if prefix_root != prior.merkle_root:
                    msg = (
                        f"History fork detected: prefix of length {prior.tree_size} "
                        f"produces {prefix_root[:12]}..., conflicting with witnessed "
                        f"{prior.merkle_root[:12]}... at seq {prior.checkpoint_seq}."
                    )
                    _record_alert(db, "HIGH", "INCONSISTENT_HISTORY_FORK", sub, msg)
                    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

        consistency_mode = "PREFIX_ROOT_VERIFIED"

    if sub.consistency_proof is not None:
        if sub.prior_tree_size is None:
            msg = "RFC 9162 consistency verification requires prior_tree_size."
            _record_alert(db, "HIGH", "RFC9162_CONSISTENCY_PROOF_FAILED", sub, msg)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

        if latest and sub.prior_tree_size != latest.tree_size:
            msg = (
                f"Consistency proof prior_tree_size ({sub.prior_tree_size}) does not match "
                f"latest witnessed tree_size ({latest.tree_size})."
            )
            _record_alert(db, "HIGH", "RFC9162_CONSISTENCY_PROOF_FAILED", sub, msg)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

        # Pin against persisted WitnessedCheckpoint.merkle_root directly
        persisted_prior = (
            db.query(WitnessedCheckpoint)
            .filter(
                (WitnessedCheckpoint.log_id == sub.log_id)
                & (WitnessedCheckpoint.tree_size == sub.prior_tree_size)
            )
            .order_by(desc(WitnessedCheckpoint.checkpoint_seq))
            .first()
        )
        if persisted_prior:
            if sub.prior_rfc9162_root and sub.prior_rfc9162_root != persisted_prior.merkle_root:
                msg = (
                    f"Submitted prior_rfc9162_root conflicts with Witness-persisted root "
                    f"for log_id={sub.log_id}, tree_size={sub.prior_tree_size}."
                )
                _record_alert(db, "HIGH", "INCONSISTENT_PRIOR_RFC9162_ROOT", sub, msg)
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)
            expected_prior_root = persisted_prior.merkle_root
        else:
            expected_prior_root = sub.prior_rfc9162_root

        if not expected_prior_root:
            msg = "RFC 9162 consistency verification requires prior_rfc9162_root."
            _record_alert(db, "HIGH", "RFC9162_CONSISTENCY_PROOF_FAILED", sub, msg)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

        if not verify_rfc9162_consistency_proof(
            first_size=sub.prior_tree_size,
            second_size=sub.tree_size,
            first_root=expected_prior_root,
            second_root=sub.merkle_root,
            proof=sub.consistency_proof,
        ):
            msg = (
                f"RFC 9162 consistency proof verification failed for transition "
                f"{sub.prior_tree_size} -> {sub.tree_size}."
            )
            _record_alert(db, "HIGH", "RFC9162_CONSISTENCY_PROOF_FAILED", sub, msg)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=msg)

        consistency_mode = (
            "PREFIX_AND_RFC9162_VERIFIED"
            if consistency_mode == "PREFIX_ROOT_VERIFIED"
            else "RFC9162_CONSISTENCY_VERIFIED"
        )

    accepted_at_iso = datetime.now(timezone.utc).isoformat()
    receipt_hash, witness_sig_hex, witness_pub_hex = sign_witness_receipt(
        log_id=sub.log_id,
        checkpoint_seq=sub.checkpoint_seq,
        tree_size=sub.tree_size,
        merkle_root=sub.merkle_root,
        checkpoint_hash=sub.checkpoint_hash,
        accepted_at=accepted_at_iso,
    )

    witnessed = WitnessedCheckpoint(
        log_id=sub.log_id,
        checkpoint_seq=sub.checkpoint_seq,
        tree_size=sub.tree_size,
        merkle_root=sub.merkle_root,
        timestamp=sub.timestamp,
        checkpoint_hash=sub.checkpoint_hash,
        signature_hex=sub.signature_hex,
        public_key_hex=sub.public_key_hex,
        consistency_mode=consistency_mode,
        accepted_at_iso=accepted_at_iso,
        receipt_hash=receipt_hash,
        witness_signature_hex=witness_sig_hex,
        witness_public_key_hex=witness_pub_hex,
    )
    db.add(witnessed)
    db.commit()
    db.refresh(witnessed)
    return witnessed
