from typing import Callable, List, Optional, Tuple

from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.record import GovernmentRecord, MonitorAlert
from app.schemas.record import WitnessCheckpointResponse
from app.services.checkpoint import get_active_log_id
from app.services.integrity import run_full_log_integrity_audit
from app.services.merkle import compute_merkle_root
from app.services.retry_queue import get_configured_witness_public_key
from witness.crypto import verify_witness_receipt


def _record_open_alert_once(
    db: Session,
    alert_type: str,
    affected_target: str,
    severity: str,
    evidence: str,
) -> Optional[MonitorAlert]:
    """Persist a MonitorAlert only if an identical OPEN (alert_type, affected_target) does not exist."""
    existing = (
        db.query(MonitorAlert)
        .filter(
            (MonitorAlert.alert_type == alert_type)
            & (MonitorAlert.affected_target == affected_target)
            & (MonitorAlert.status == "OPEN")
        )
        .first()
    )
    if existing:
        return None
    alert = MonitorAlert(
        alert_type=alert_type,
        affected_target=affected_target,
        severity=severity,
        evidence=evidence,
        status="OPEN",
    )
    db.add(alert)
    return alert


def run_monitor_cycle(
    db: Session,
    fetch_witness_fn: Optional[Callable[[str, Optional[str]], Optional[dict]]] = None,
) -> List[MonitorAlert]:
    """
    Run full log integrity audit and Witness comparison, persisting new OPEN alerts
    without duplicating existing OPEN alerts.
    An unreachable Witness is never recorded as tampering.
    """
    created_alerts: List[MonitorAlert] = []
    _, _, integrity_alerts = run_full_log_integrity_audit(db)

    for ia in integrity_alerts:
        target = ia.record_number or (f"log_index:{ia.log_index}" if ia.log_index is not None else "authority_log")
        saved = _record_open_alert_once(
            db=db,
            alert_type=ia.alert_type,
            affected_target=target,
            severity=ia.severity,
            evidence=ia.message,
        )
        if saved is not None:
            created_alerts.append(saved)

    # Witness comparison (ignore unreachable witness; only alert on actual cryptographic mismatch/rollback)
    settings = get_settings()
    try:
        witness_url = settings.get_witness_base_url()
    except ValueError:
        witness_url = ""

    if witness_url:
        if fetch_witness_fn is None:
            from app.api.routes.audit import _fetch_witness_status
            fetch_witness_fn = _fetch_witness_status
        active_log_id = get_active_log_id(db)
        try:
            witness_data = fetch_witness_fn(witness_url, active_log_id)
        except Exception:
            witness_data = None

        if witness_data and witness_data.get("latest_checkpoint"):
            wit_cp = WitnessCheckpointResponse(**witness_data["latest_checkpoint"])
            configured_wit_pub = get_configured_witness_public_key()
            key_matches = (
                not configured_wit_pub
                or wit_cp.witness_public_key_hex == configured_wit_pub
            )
            sig_ok = bool(
                wit_cp.receipt_hash
                and wit_cp.witness_signature_hex
                and wit_cp.witness_public_key_hex
                and verify_witness_receipt(
                    log_id=wit_cp.log_id,
                    checkpoint_seq=wit_cp.checkpoint_seq,
                    tree_size=wit_cp.tree_size,
                    merkle_root=wit_cp.merkle_root,
                    checkpoint_hash=wit_cp.checkpoint_hash,
                    accepted_at=wit_cp.accepted_at,
                    receipt_hash=wit_cp.receipt_hash,
                    witness_signature_hex=wit_cp.witness_signature_hex,
                    witness_public_key_hex=wit_cp.witness_public_key_hex,
                )
            )
            if not (key_matches and sig_ok):
                saved = _record_open_alert_once(
                    db=db,
                    alert_type="WITNESS_RECEIPT_INVALID",
                    affected_target=f"checkpoint:{wit_cp.checkpoint_seq}",
                    severity="HIGH",
                    evidence="Latest witness acceptance receipt failed Ed25519 verification or key match.",
                )
                if saved is not None:
                    created_alerts.append(saved)

            all_hashes = [
                row[0]
                for row in db.query(GovernmentRecord.document_hash)
                .order_by(asc(GovernmentRecord.log_index))
                .all()
            ]
            if len(all_hashes) < wit_cp.tree_size:
                saved = _record_open_alert_once(
                    db=db,
                    alert_type="ROLLBACK_DETECTED",
                    affected_target=f"checkpoint:{wit_cp.checkpoint_seq}",
                    severity="HIGH",
                    evidence=(
                        f"Authority tree_size ({len(all_hashes)}) is smaller than independently "
                        f"witnessed tree_size ({wit_cp.tree_size})."
                    ),
                )
                if saved is not None:
                    created_alerts.append(saved)
            else:
                prefix_root = compute_merkle_root(all_hashes[: wit_cp.tree_size])
                if prefix_root != wit_cp.merkle_root:
                    saved = _record_open_alert_once(
                        db=db,
                        alert_type="SPLIT_VIEW_OR_FORK_DETECTED",
                        affected_target=f"checkpoint:{wit_cp.checkpoint_seq}",
                        severity="HIGH",
                        evidence=(
                            f"Authority Merkle root ({prefix_root[:12]}...) conflicts with "
                            f"witnessed root ({wit_cp.merkle_root[:12]}...) at tree_size {wit_cp.tree_size}."
                        ),
                    )
                    if saved is not None:
                        created_alerts.append(saved)

    if created_alerts:
        db.commit()
        for a in created_alerts:
            db.refresh(a)

    return created_alerts
