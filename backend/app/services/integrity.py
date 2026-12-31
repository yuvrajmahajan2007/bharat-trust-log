import json
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.checkpoint import SignedCheckpoint
from app.models.record import GovernmentRecord
from app.schemas.record import IntegrityAlert
from app.services.checkpoint import (
    get_active_log_id,
    get_trusted_authority_public_keys,
    parse_checkpoint_timestamp_utc,
    validate_checkpoint,
)
from app.services.crypto import (
    canonical_record_payload,
    sha256_hex,
    verify_digest_signature,
)
from app.services.merkle import compute_merkle_root

GENESIS_PREVIOUS_HASH = "0" * 64


def find_chain_revocation(db: Session, record_number: str) -> Optional[GovernmentRecord]:
    """
    Walk up to the root of a record's version chain and inspect the entire
    chain (root + all descendants). Return the first REVOKED record if any
    member of the chain is revoked, otherwise None.
    """
    current = (
        db.query(GovernmentRecord)
        .filter(GovernmentRecord.record_number == record_number)
        .first()
    )
    if not current:
        return None

    visited_up = {current.record_number}
    root = current
    while root.parent_record_number and root.parent_record_number not in visited_up:
        parent = (
            db.query(GovernmentRecord)
            .filter(GovernmentRecord.record_number == root.parent_record_number)
            .first()
        )
        if not parent:
            break
        visited_up.add(parent.record_number)
        root = parent

    queue = [root]
    visited_down = {root.record_number}
    while queue:
        node = queue.pop(0)
        if node.record_action == "REVOKED" or node.status == "REVOKED":
            return node
        children = (
            db.query(GovernmentRecord)
            .filter(GovernmentRecord.parent_record_number == node.record_number)
            .order_by(asc(GovernmentRecord.log_index))
            .all()
        )
        for child in children:
            if child.record_number not in visited_down:
                visited_down.add(child.record_number)
                queue.append(child)
    return None


def _parse_iso_utc(ts_str: str) -> Optional[datetime]:
    try:
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _resolve_timezone(tz_name: str):
    clean = (tz_name or "UTC").strip()
    try:
        return ZoneInfo(clean)
    except Exception:
        if clean in {"Asia/Kolkata", "Asia/Calcutta", "IST"}:
            return timezone(timedelta(hours=5, minutes=30))
        return timezone.utc


def evaluate_backdating_discrepancy(
    rec: GovernmentRecord,
    checkpoints_asc: List[SignedCheckpoint],
    tz_name: str,
    tolerance_days: int,
    record_hashes: List[str],
    active_log_id: str,
) -> Tuple[Optional[IntegrityAlert], str, Optional[int], str]:
    """
    Compare claimed_issue_date against the earliest checkpoint covering rec.log_index
    (strongest available anchor), falling back to rec.created_at (explicitly labelled weaker).
    Returns (alert_or_none, status_label, discrepancy_days, timestamp_source).
    """
    if rec.claimed_issue_date is None:
        return None, "NOT_PERFORMED", None, "none"

    tz = _resolve_timezone(tz_name)

    covering_cp = None
    trusted_keys = None
    for cp in checkpoints_asc:
        if cp.tree_size <= rec.log_index:
            continue
        if trusted_keys is None:
            trusted_keys = get_trusted_authority_public_keys()
        # Fail closed: never fall through to another timestamp past a bad checkpoint.
        if validate_checkpoint(cp, record_hashes, active_log_id, trusted_keys):
            source = f"invalid_checkpoint_seq_{cp.checkpoint_seq}"
            return None, "CHECKPOINT_VALIDATION_FAILED", None, source
        if cp.log_id == active_log_id:
            covering_cp = cp
            break
    trusted_dt: Optional[datetime] = None
    timestamp_source = "server_created_at (weaker: not yet checkpointed)"
    if covering_cp is not None:
        parsed_cp_dt = parse_checkpoint_timestamp_utc(covering_cp.timestamp)
        if parsed_cp_dt is None:
            source = f"invalid_checkpoint_seq_{covering_cp.checkpoint_seq}"
            return None, "CHECKPOINT_VALIDATION_FAILED", None, source
        trusted_dt = parsed_cp_dt
        timestamp_source = f"first_checkpoint_seq_{covering_cp.checkpoint_seq}"

    if trusted_dt is None:
        created_dt = rec.created_at
        if created_dt.tzinfo is None:
            created_dt = created_dt.replace(tzinfo=timezone.utc)
        trusted_dt = created_dt.astimezone(timezone.utc)

    trusted_local_date = trusted_dt.astimezone(tz).date()
    discrepancy_days = (trusted_local_date - rec.claimed_issue_date).days

    if discrepancy_days > tolerance_days:
        alert = IntegrityAlert(
            severity="MEDIUM",
            alert_type="CLAIMED_ISSUE_DATE_PRECEDES_LOG_DATE",
            record_number=rec.record_number,
            log_index=rec.log_index,
            claimed_issue_date=rec.claimed_issue_date.isoformat(),
            trusted_log_date=trusted_local_date.isoformat(),
            timestamp_source=timestamp_source,
            discrepancy_days=discrepancy_days,
            message=(
                f"Suspicious date discrepancy requiring review: {rec.record_number} claims issue date "
                f"{rec.claimed_issue_date.isoformat()}, which precedes trusted logging date "
                f"{trusted_local_date.isoformat()} ({timestamp_source}) by {discrepancy_days} day(s) "
                f"(tolerance: {tolerance_days} day(s)). Note: legitimate delayed submission is possible."
            ),
        )
        return alert, "SUSPICIOUS_BACKDATING_REVIEW_REQUIRED", discrepancy_days, timestamp_source

    return None, "WITHIN_TOLERANCE", discrepancy_days, timestamp_source


def run_full_log_integrity_audit(db: Session) -> Tuple[str, str, List[IntegrityAlert]]:
    """
    Walk the entire transparency log in log_index order and verify:
    1. Sequence continuity (detects deleted or reordered records)
    2. Hash chain linkage (previous_hash == prior document_hash)
    3. Canonical SHA-256 digest integrity (detects rewritten fields)
    4. Ed25519 signature validity
    5. Prefix Merkle root consistency
    6. Backdating discrepancy checks (claimed_issue_date vs earliest checkpoint / created_at)
    """
    settings = get_settings()
    records = db.query(GovernmentRecord).order_by(asc(GovernmentRecord.log_index)).all()
    checkpoints_asc = db.query(SignedCheckpoint).order_by(asc(SignedCheckpoint.checkpoint_seq)).all()
    alerts: List[IntegrityAlert] = []
    running_hashes: List[str] = []

    active_log_id = get_active_log_id(db)
    all_hashes = [r.document_hash for r in records]

    if checkpoints_asc:
        trusted_keys = get_trusted_authority_public_keys()
        for cp in checkpoints_asc:
            reason = validate_checkpoint(cp, all_hashes, active_log_id, trusted_keys)
            if reason:
                alerts.append(
                    IntegrityAlert(
                        severity="HIGH",
                        alert_type="INVALID_SIGNED_CHECKPOINT",
                        message=f"Checkpoint seq {cp.checkpoint_seq} is invalid: {reason}.",
                    )
                )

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
                claimed_issue_date=rec.claimed_issue_date,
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

        backdating_alert, _, _, _ = evaluate_backdating_discrepancy(
            rec=rec,
            checkpoints_asc=checkpoints_asc,
            tz_name=settings.BACKDATING_TIMEZONE,
            tolerance_days=settings.BACKDATING_TOLERANCE_DAYS,
            record_hashes=all_hashes,
            active_log_id=active_log_id,
        )
        if backdating_alert is not None:
            alerts.append(backdating_alert)

    current_root = compute_merkle_root(running_hashes)
    has_high_alert = any(a.severity == "HIGH" for a in alerts)
    status = "COMPROMISED" if has_high_alert else "HEALTHY"
    return status, current_root, alerts
