from typing import List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import asc, desc, func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.checkpoint import SignedCheckpoint, WitnessDeliveryQueue
from app.models.record import AuditEvent, GovernmentRecord
from app.schemas.record import (
    AuditEventResponse,
    AuditSummaryResponse,
    CheckpointResponse,
    DeliveryQueueItemResponse,
    IntegrityAlert,
    WitnessAlertResponse,
    WitnessCheckpointResponse,
)
from app.services.checkpoint import get_active_log_id, verify_checkpoint_signature
from app.services.crypto import DEV_KEY_FILE, get_key_fingerprint, get_public_key_hex
from app.services.integrity import run_full_log_integrity_audit
from app.services.merkle import (
    compute_rfc9162_root,
    generate_rfc9162_consistency_proof,
    verify_rfc9162_consistency_proof,
)
from app.services.key_manager import LocalDevKeyProvider
from app.services.mtls import create_witness_httpx_client
from app.services.retry_queue import get_configured_witness_public_key
from app.services.service_auth import compute_hmac_headers
from witness.crypto import verify_witness_receipt

router = APIRouter(prefix="/audit", tags=["Audit"])

WITNESS_STATUS_NOTE = (
    "Remote-Capable Independent Witness Architecture: Witness maintains its own database, "
    "Ed25519 identity, and HMAC-authenticated API. (Localhost dev mode is not geographically independent.)"
)


def _fetch_witness_status(witness_url: str, log_id: Optional[str] = None) -> Optional[dict]:
    settings = get_settings()
    try:
        headers = compute_hmac_headers(
            secret=settings.get_witness_shared_secret(),
            method="GET",
            path="/witness/status",
            body_bytes=b"",
        )
        params = {"log_id": log_id} if log_id else None
        with create_witness_httpx_client(settings, timeout=3.0) as client:
            resp = client.get(f"{witness_url.rstrip('/')}/witness/status", headers=headers, params=params)
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        return None
    return None


@router.get("/summary", response_model=AuditSummaryResponse)
def get_audit_summary(db: Session = Depends(get_db)) -> AuditSummaryResponse:
    """Run full-log cryptographic verification and cross-check against the independent witness."""
    settings = get_settings()
    total_records = db.query(func.count(GovernmentRecord.id)).scalar() or 0
    total_departments = db.query(func.count(func.distinct(GovernmentRecord.department))).scalar() or 0

    integrity_status, current_merkle_root, alerts = run_full_log_integrity_audit(db)

    latest = db.query(GovernmentRecord).order_by(desc(GovernmentRecord.log_index)).first()
    events = db.query(AuditEvent).order_by(desc(AuditEvent.created_at)).limit(25).all()

    latest_auth_cp = db.query(SignedCheckpoint).order_by(desc(SignedCheckpoint.checkpoint_seq)).first()
    auth_cp_resp = (
        CheckpointResponse(
            log_id=latest_auth_cp.log_id,
            checkpoint_seq=latest_auth_cp.checkpoint_seq,
            tree_size=latest_auth_cp.tree_size,
            merkle_root=latest_auth_cp.merkle_root,
            timestamp=latest_auth_cp.timestamp,
            checkpoint_hash=latest_auth_cp.checkpoint_hash,
            signature_hex=latest_auth_cp.signature_hex,
            public_key_hex=latest_auth_cp.public_key_hex,
            signing_key_id=latest_auth_cp.signing_key_id,
        )
        if latest_auth_cp
        else None
    )

    try:
        target_witness_url = settings.get_witness_base_url()
    except ValueError as exc:
        target_witness_url = ""
        alerts.append(
            IntegrityAlert(
                severity="HIGH",
                alert_type="INSECURE_WITNESS_URL",
                message=str(exc),
            )
        )
        integrity_status = "COMPROMISED"

    active_log_id = get_active_log_id(db)
    witness_data = _fetch_witness_status(target_witness_url, active_log_id) if target_witness_url else None
    witness_health = "UNREACHABLE"
    witness_cp_resp: Optional[WitnessCheckpointResponse] = None
    witness_last_verified_at: Optional[str] = None
    witness_alerts: List[WitnessAlertResponse] = []
    witness_key_fingerprint: Optional[str] = None
    witness_receipt_verified: Optional[bool] = None

    configured_wit_pub = get_configured_witness_public_key()
    if configured_wit_pub:
        witness_key_fingerprint = get_key_fingerprint(configured_wit_pub)

    if witness_data:
        witness_health = witness_data.get("status", "ONLINE")
        if witness_data.get("witness_key_fingerprint"):
            witness_key_fingerprint = witness_data.get("witness_key_fingerprint")
        raw_cp = witness_data.get("latest_checkpoint")
        if raw_cp:
            witness_cp_resp = WitnessCheckpointResponse(**raw_cp)
            witness_last_verified_at = witness_cp_resp.accepted_at

            if (
                witness_cp_resp.receipt_hash
                and witness_cp_resp.witness_signature_hex
                and witness_cp_resp.witness_public_key_hex
            ):
                key_matches = (
                    not configured_wit_pub
                    or witness_cp_resp.witness_public_key_hex == configured_wit_pub
                )
                sig_ok = verify_witness_receipt(
                    log_id=witness_cp_resp.log_id,
                    checkpoint_seq=witness_cp_resp.checkpoint_seq,
                    tree_size=witness_cp_resp.tree_size,
                    merkle_root=witness_cp_resp.merkle_root,
                    checkpoint_hash=witness_cp_resp.checkpoint_hash,
                    accepted_at=witness_cp_resp.accepted_at,
                    receipt_hash=witness_cp_resp.receipt_hash,
                    witness_signature_hex=witness_cp_resp.witness_signature_hex,
                    witness_public_key_hex=witness_cp_resp.witness_public_key_hex,
                )
                witness_receipt_verified = key_matches and sig_ok
                if not witness_receipt_verified:
                    alerts.append(
                        IntegrityAlert(
                            severity="HIGH",
                            alert_type="WITNESS_RECEIPT_INVALID",
                            message="Latest witness acceptance receipt failed Ed25519 verification or key match!",
                        )
                    )
                    integrity_status = "COMPROMISED"

            if total_records < witness_cp_resp.tree_size:
                alerts.append(
                    IntegrityAlert(
                        severity="HIGH",
                        alert_type="ROLLBACK_DETECTED",
                        message=(
                            f"Authority tree_size ({total_records}) is smaller than independently "
                            f"witnessed tree_size ({witness_cp_resp.tree_size}). "
                            "Possible tail truncation or log rollback!"
                        ),
                    )
                )
                integrity_status = "COMPROMISED"
            elif (
                total_records == witness_cp_resp.tree_size
                and current_merkle_root != witness_cp_resp.merkle_root
            ):
                alerts.append(
                    IntegrityAlert(
                        severity="HIGH",
                        alert_type="SPLIT_VIEW_OR_FORK_DETECTED",
                        message=(
                            f"Authority Merkle root ({current_merkle_root[:12]}...) conflicts with "
                            f"witnessed root ({witness_cp_resp.merkle_root[:12]}...) at tree_size {total_records}."
                        ),
                    )
                )
                integrity_status = "COMPROMISED"

        for wa in witness_data.get("alerts", []):
            witness_alerts.append(WitnessAlertResponse(**wa))

    pending_queue_count = (
        db.query(WitnessDeliveryQueue)
        .filter(WitnessDeliveryQueue.delivery_status.in_(("PENDING", "RETRYING", "FAILED")))
        .count()
    )
    failed_queue_count = (
        db.query(WitnessDeliveryQueue)
        .filter(WitnessDeliveryQueue.delivery_status == "FAILED")
        .count()
    )
    auth_pub_hex = get_public_key_hex()
    last_delivered = (
        db.query(WitnessDeliveryQueue)
        .filter(WitnessDeliveryQueue.delivery_status == "WITNESSED")
        .order_by(desc(WitnessDeliveryQueue.witnessed_at))
        .first()
    )
    queue_items = (
        db.query(WitnessDeliveryQueue)
        .order_by(desc(WitnessDeliveryQueue.checkpoint_seq))
        .limit(15)
        .all()
    )

    return AuditSummaryResponse(
        total_records=total_records,
        total_departments=total_departments,
        current_merkle_root=current_merkle_root,
        latest_record_number=latest.record_number if latest else None,
        public_key_hex=auth_pub_hex,
        authority_key_fingerprint=get_key_fingerprint(auth_pub_hex),
        witness_key_fingerprint=witness_key_fingerprint,
        witness_base_url=settings.get_sanitized_witness_url(),
        witness_receipt_verified=witness_receipt_verified,
        integrity_status=integrity_status,
        witness_status=WITNESS_STATUS_NOTE,
        witness_health=witness_health,
        witness_last_verified_at=witness_last_verified_at,
        pending_queue_count=pending_queue_count,
        failed_queue_count=failed_queue_count,
        last_successful_delivery_at=last_delivered.witnessed_at if last_delivered else None,
        latest_authority_checkpoint=auth_cp_resp,
        latest_witnessed_checkpoint=witness_cp_resp,
        delivery_queue=[
            DeliveryQueueItemResponse(
                id=q.id,
                checkpoint_seq=q.checkpoint_seq,
                tree_size=q.tree_size,
                merkle_root=q.merkle_root,
                delivery_status=q.delivery_status,
                attempt_count=q.attempt_count,
                max_attempts=q.max_attempts,
                next_retry_at=q.next_retry_at,
                last_attempt_at=q.last_attempt_at,
                witnessed_at=q.witnessed_at,
                last_error=q.last_error,
                created_at=q.created_at,
            )
            for q in queue_items
        ],
        witness_alerts=witness_alerts,
        integrity_alerts=alerts,
        recent_events=[
            AuditEventResponse(
                id=e.id,
                event_type=e.event_type,
                record_id=e.record_id,
                record_number=e.record_number,
                actor=e.actor,
                details=e.details,
                merkle_root=e.merkle_root,
                created_at=e.created_at,
            )
            for e in events
        ],
    )


@router.get("/events", response_model=List[AuditEventResponse])
def list_audit_events(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> List[AuditEventResponse]:
    """List append-only audit trail events."""
    events = db.query(AuditEvent).order_by(desc(AuditEvent.created_at)).limit(limit).all()
    return [
        AuditEventResponse(
            id=e.id,
            event_type=e.event_type,
            record_id=e.record_id,
            record_number=e.record_number,
            actor=e.actor,
            details=e.details,
            merkle_root=e.merkle_root,
            created_at=e.created_at,
        )
        for e in events
    ]


@router.get("/keys")
def list_public_signing_keys() -> dict:
    """Return non-secret public key metadata for Authority (never exposes private keys)."""
    settings = get_settings()
    provider = LocalDevKeyProvider(
        role="AUTHORITY",
        keystore_path=DEV_KEY_FILE.parent / ".dev_authority_keystore.json",
        legacy_single_key_path=DEV_KEY_FILE,
        env_private_key_hex=settings.ED25519_PRIVATE_KEY_HEX,
        app_env=settings.APP_ENV,
    )
    return {
        "provider": settings.KEY_PROVIDER,
        "active_key_id": provider.get_active_key_id(),
        "keys": [k.to_public_dict() for k in provider.list_public_keys()],
    }


@router.get("/consistency")
def get_rfc9162_consistency(
    first_size: int = Query(..., ge=0),
    second_size: Optional[int] = Query(default=None, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    """
    Generate and verify an RFC 9162 Merkle consistency proof between first_size and second_size
    over the current ordered Authority record hashes.
    """
    records = db.query(GovernmentRecord).order_by(asc(GovernmentRecord.log_index)).all()
    hashes = [r.document_hash for r in records]
    target_second = len(hashes) if second_size is None else second_size
    if target_second > len(hashes) or first_size > target_second:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid tree sizes: first_size={first_size}, second_size={target_second}, log_size={len(hashes)}.",
        )

    active_log_id = get_active_log_id(db)
    first_root = compute_rfc9162_root(hashes[:first_size])
    second_root = compute_rfc9162_root(hashes[:target_second])
    proof = generate_rfc9162_consistency_proof(hashes[:target_second], first_size)
    verified = verify_rfc9162_consistency_proof(
        first_size=first_size,
        second_size=target_second,
        first_root=first_root,
        second_root=second_root,
        proof=proof,
    )

    cp1 = (
        db.query(SignedCheckpoint)
        .filter((SignedCheckpoint.log_id == active_log_id) & (SignedCheckpoint.tree_size == first_size))
        .order_by(desc(SignedCheckpoint.checkpoint_seq))
        .first()
    )
    cp2 = (
        db.query(SignedCheckpoint)
        .filter((SignedCheckpoint.log_id == active_log_id) & (SignedCheckpoint.tree_size == target_second))
        .order_by(desc(SignedCheckpoint.checkpoint_seq))
        .first()
    )

    def _cp_meta(cp: Optional[SignedCheckpoint]) -> Optional[dict]:
        if not cp:
            return None
        sig_ok = verify_checkpoint_signature(
            log_id=cp.log_id,
            checkpoint_seq=cp.checkpoint_seq,
            tree_size=cp.tree_size,
            merkle_root=cp.merkle_root,
            timestamp=cp.timestamp,
            checkpoint_hash=cp.checkpoint_hash,
            signature_hex=cp.signature_hex,
            public_key_hex=cp.public_key_hex,
        )
        q_item = (
            db.query(WitnessDeliveryQueue)
            .filter(WitnessDeliveryQueue.checkpoint_hash == cp.checkpoint_hash)
            .first()
        )
        return {
            "checkpoint_seq": cp.checkpoint_seq,
            "log_id": cp.log_id,
            "tree_size": cp.tree_size,
            "timestamp": cp.timestamp,
            "signature_valid": sig_ok,
            "witnessed": bool(q_item and q_item.delivery_status == "WITNESSED"),
        }

    return {
        "algorithm": "RFC_9162_SHA256",
        "log_id": active_log_id,
        "first_size": first_size,
        "second_size": target_second,
        "first_root": first_root,
        "second_root": second_root,
        "proof": proof,
        "subproof_steps": [
            {"step_index": i + 1, "node_hash": h, "role": "SUBPROOF_NODE"}
            for i, h in enumerate(proof)
        ],
        "verified": verified,
        "status": "VALID" if verified else "INVALID",
        "first_checkpoint": _cp_meta(cp1),
        "second_checkpoint": _cp_meta(cp2),
    }


class ConsistencyVerifyRequest(BaseModel):
    first_size: int
    second_size: int
    first_root: str
    second_root: str
    proof: List[str] = Field(default_factory=list)
    log_id: Optional[str] = None
    expected_log_id: Optional[str] = None
    first_checkpoint_seq: Optional[int] = None
    second_checkpoint_seq: Optional[int] = None


@router.post("/consistency/verify")
def verify_rfc9162_consistency_submission(
    payload: ConsistencyVerifyRequest,
    db: Session = Depends(get_db),
) -> dict:
    """
    Independently verify an RFC 9162 consistency proof submission, enforcing
    tree size ordering, log_id matching, checkpoint signature checks, and SUBPROOF math.
    """
    if payload.first_size < 0 or payload.second_size < 0 or payload.first_size > payload.second_size:
        return {
            "verified": False,
            "status": "INVALID",
            "reason": f"Invalid tree sizes: first_size={payload.first_size} must be <= second_size={payload.second_size} and non-negative.",
        }

    if payload.expected_log_id and payload.log_id and payload.log_id != payload.expected_log_id:
        return {
            "verified": False,
            "status": "INVALID",
            "reason": f"Log ID mismatch: '{payload.log_id}' != '{payload.expected_log_id}'.",
        }

    for seq in (payload.first_checkpoint_seq, payload.second_checkpoint_seq):
        if seq is not None:
            cp = db.query(SignedCheckpoint).filter(SignedCheckpoint.checkpoint_seq == seq).first()
            if not cp:
                return {
                    "verified": False,
                    "status": "INCOMPLETE",
                    "reason": f"Referenced checkpoint seq #{seq} not found.",
                }
            if payload.expected_log_id and cp.log_id != payload.expected_log_id:
                return {
                    "verified": False,
                    "status": "INVALID",
                    "reason": f"Checkpoint #{seq} belongs to log_id '{cp.log_id}', expected '{payload.expected_log_id}'.",
                }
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
                return {
                    "verified": False,
                    "status": "INVALID",
                    "reason": f"Checkpoint #{seq} failed Ed25519 signature verification.",
                }

    if 0 < payload.first_size < payload.second_size and len(payload.proof) == 0:
        return {
            "verified": False,
            "status": "INCOMPLETE",
            "reason": "Missing consistency proof nodes for non-empty tree growth.",
        }

    ok = verify_rfc9162_consistency_proof(
        first_size=payload.first_size,
        second_size=payload.second_size,
        first_root=payload.first_root,
        second_root=payload.second_root,
        proof=payload.proof,
    )
    return {
        "verified": ok,
        "status": "VALID" if ok else "INVALID",
        "reason": (
            f"RFC 9162 SUBPROOF verified: tree size {payload.first_size} -> {payload.second_size} is append-only consistent."
            if ok
            else "RFC 9162 consistency proof verification FAILED (tampered proof, root mismatch, or forked history)."
        ),
    }
