import json
from typing import List, Tuple

from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.models.record import GovernmentRecord
from app.schemas.record import IntegrityAlert
from app.services.crypto import (
    canonical_record_payload,
    sha256_hex,
    verify_digest_signature,
)
from app.services.merkle import compute_merkle_root

GENESIS_PREVIOUS_HASH = "0" * 64


def run_full_log_integrity_audit(db: Session) -> Tuple[str, str, List[IntegrityAlert]]:
    """
    Walk the entire transparency log in log_index order and verify:
    1. Sequence continuity (detects deleted or reordered records)
    2. Hash chain linkage (previous_hash == prior document_hash)
    3. Canonical SHA-256 digest integrity (detects rewritten fields)
    4. Ed25519 signature validity
    5. Prefix Merkle root consistency
    """
    records = db.query(GovernmentRecord).order_by(asc(GovernmentRecord.log_index)).all()
    alerts: List[IntegrityAlert] = []
    running_hashes: List[str] = []

    for expected_idx, rec in enumerate(records):
        if rec.log_index != expected_idx:
            alerts.append(
                IntegrityAlert(
                    severity="HIGH",
                    alert_type="SEQUENCE_GAP_OR_REORDER",
                    record_number=rec.record_number,
                    log_index=rec.log_index,
                    message=(
                        f"Expected log_index {expected_idx} but found {rec.log_index} "
                        f"for {rec.record_number}. Possible deletion or reordering."
                    ),
                )
            )

        expected_prev = (
            GENESIS_PREVIOUS_HASH if expected_idx == 0 else records[expected_idx - 1].document_hash
        )
        if rec.previous_hash != expected_prev:
            alerts.append(
                IntegrityAlert(
                    severity="HIGH",
                    alert_type="CHAIN_LINK_MISMATCH",
                    record_number=rec.record_number,
                    log_index=rec.log_index,
                    message=(
                        f"previous_hash mismatch at {rec.record_number} (index {rec.log_index}). "
                        "Chain continuity is broken."
                    ),
                )
            )

        try:
            meta = json.loads(rec.metadata_json) if rec.metadata_json else {}
        except json.JSONDecodeError:
            meta = {}

        recomputed_hash = sha256_hex(
            canonical_record_payload(
                record_number=rec.record_number,
                log_index=rec.log_index,
                title=rec.title,
                department=rec.department,
                category=rec.category,
                issued_by=rec.issued_by,
                recipient_name=rec.recipient_name,
                summary=rec.summary,
                metadata=meta,
                previous_hash=rec.previous_hash,
                record_action=rec.record_action,
                version=rec.version,
                parent_record_number=rec.parent_record_number,
                commitment_salt=rec.commitment_salt,
            )
        )
        if recomputed_hash != rec.document_hash:
            alerts.append(
                IntegrityAlert(
                    severity="HIGH",
                    alert_type="HASH_TAMPERING_DETECTED",
                    record_number=rec.record_number,
                    log_index=rec.log_index,
                    message=(
                        f"Canonical SHA-256 mismatch for {rec.record_number}. "
                        "Stored record fields were modified after anchoring."
                    ),
                )
            )

        if not verify_digest_signature(rec.document_hash, rec.signature_hex, rec.public_key_hex):
            alerts.append(
                IntegrityAlert(
                    severity="HIGH",
                    alert_type="INVALID_ED25519_SIGNATURE",
                    record_number=rec.record_number,
                    log_index=rec.log_index,
                    message=f"Ed25519 signature verification failed for {rec.record_number}.",
                )
            )

        running_hashes.append(rec.document_hash)
        expected_root = compute_merkle_root(running_hashes)
        if rec.merkle_root_at_issue != expected_root:
            alerts.append(
                IntegrityAlert(
                    severity="HIGH",
                    alert_type="MERKLE_ROOT_MISMATCH",
                    record_number=rec.record_number,
                    log_index=rec.log_index,
                    message=f"Merkle root at issue mismatch for {rec.record_number}.",
                )
            )

    current_root = compute_merkle_root(running_hashes)
    status = "COMPROMISED" if alerts else "HEALTHY"
    return status, current_root, alerts
