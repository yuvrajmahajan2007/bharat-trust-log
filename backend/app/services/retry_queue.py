import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, List, Optional

import httpx
from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.checkpoint import SignedCheckpoint, WitnessDeliveryQueue
from app.models.record import AuditEvent
from app.services.checkpoint import verify_checkpoint_signature
from app.services.merkle import compute_rfc9162_root, generate_rfc9162_consistency_proof
from app.services.mtls import create_witness_httpx_client
from app.services.service_auth import compute_hmac_headers
from witness.crypto import verify_witness_receipt


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def get_configured_witness_public_key() -> Optional[str]:
    """Return configured witness public key, or local dev witness public key in dev mode."""
    settings = get_settings()
    if settings.WITNESS_PUBLIC_KEY_HEX.strip():
        return settings.WITNESS_PUBLIC_KEY_HEX.strip()
    dev_file = Path("witness/.dev_witness_ed25519_key.json")
    if settings.APP_ENV != "production" and dev_file.exists():
        return json.loads(dev_file.read_text(encoding="utf-8")).get("public_key_hex")
    return None


def default_post_to_witness(witness_url: str, payload: dict) -> httpx.Response:
    """Submit an HMAC-authenticated signed checkpoint payload to the witness."""
    settings = get_settings()
    body_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    headers = compute_hmac_headers(
        secret=settings.get_witness_shared_secret(),
        method="POST",
        path="/witness/checkpoints",
        body_bytes=body_bytes,
    )
    headers["Content-Type"] = "application/json"
    with create_witness_httpx_client(settings, timeout=5.0) as client:
        return client.post(
            f"{witness_url.rstrip('/')}/witness/checkpoints",
            content=body_bytes,
            headers=headers,
        )


def enqueue_checkpoint(
    db: Session,
    cp: SignedCheckpoint,
    leaf_hashes: List[str],
) -> WitnessDeliveryQueue:
    """Persist a newly issued authority checkpoint into the witness delivery queue."""
    settings = get_settings()
    existing = (
        db.query(WitnessDeliveryQueue)
        .filter(WitnessDeliveryQueue.checkpoint_hash == cp.checkpoint_hash)
        .first()
    )
    if existing:
        return existing

    item = WitnessDeliveryQueue(
        checkpoint_seq=cp.checkpoint_seq,
        log_id=cp.log_id,
        tree_size=cp.tree_size,
        merkle_root=cp.merkle_root,
        timestamp=cp.timestamp,
        checkpoint_hash=cp.checkpoint_hash,
        signature_hex=cp.signature_hex,
        public_key_hex=cp.public_key_hex,
        leaf_hashes_json=json.dumps(leaf_hashes),
        delivery_status="PENDING",
        attempt_count=0,
        max_attempts=settings.WITNESS_MAX_RETRIES,
        next_retry_at=utc_now(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def deliver_queue_item(
    db: Session,
    item: WitnessDeliveryQueue,
    post_fn: Optional[Callable[[str, dict], httpx.Response]] = None,
) -> Optional[dict]:
    """
    Attempt delivery of a single queued checkpoint to the witness.
    Returns the witness JSON response dict on acceptance, or None otherwise.
    """
    if item.delivery_status == "WITNESSED":
        return None

    settings = get_settings()
    sender = post_fn or default_post_to_witness

    # Security check: verify local Ed25519 signature & canonical hash before delivery
    if not verify_checkpoint_signature(
        log_id=item.log_id,
        checkpoint_seq=item.checkpoint_seq,
        tree_size=item.tree_size,
        merkle_root=item.merkle_root,
        timestamp=item.timestamp,
        checkpoint_hash=item.checkpoint_hash,
        signature_hex=item.signature_hex,
        public_key_hex=item.public_key_hex,
    ):
        item.attempt_count += 1
        item.last_attempt_at = utc_now()
        item.delivery_status = "FAILED"
        item.next_retry_at = None
        item.last_error = "Local signature verification failed before witness delivery."
        db.add(
            AuditEvent(
                event_type="CHECKPOINT_WITNESS_FAILED",
                record_number=f"CP-{item.checkpoint_seq}",
                actor="Witness Retry Queue",
                details=item.last_error,
                merkle_root=item.merkle_root,
            )
        )
        db.commit()
        db.refresh(item)
        return None

    try:
        leaf_hashes = json.loads(item.leaf_hashes_json) if item.leaf_hashes_json else []
    except json.JSONDecodeError:
        leaf_hashes = []

    payload = {
        "log_id": item.log_id,
        "checkpoint_seq": item.checkpoint_seq,
        "tree_size": item.tree_size,
        "merkle_root": item.merkle_root,
        "timestamp": item.timestamp,
        "checkpoint_hash": item.checkpoint_hash,
        "signature_hex": item.signature_hex,
        "public_key_hex": item.public_key_hex,
        "leaf_hashes": leaf_hashes,
    }
    if leaf_hashes and len(leaf_hashes) == item.tree_size:
        payload["rfc9162_root"] = compute_rfc9162_root(leaf_hashes)
        prior_witnessed = (
            db.query(WitnessDeliveryQueue)
            .filter(
                (WitnessDeliveryQueue.log_id == item.log_id)
                & (WitnessDeliveryQueue.delivery_status == "WITNESSED")
                & (WitnessDeliveryQueue.tree_size <= item.tree_size)
            )
            .order_by(WitnessDeliveryQueue.checkpoint_seq.desc())
            .first()
        )
        if prior_witnessed:
            payload["prior_tree_size"] = prior_witnessed.tree_size
            payload["prior_rfc9162_root"] = compute_rfc9162_root(leaf_hashes[: prior_witnessed.tree_size])
            payload["consistency_proof"] = generate_rfc9162_consistency_proof(
                leaf_hashes, prior_witnessed.tree_size
            )

    item.attempt_count += 1
    item.last_attempt_at = utc_now()

    try:
        resp = sender(settings.get_witness_base_url(), payload)
        if resp.status_code in (200, 201):
            witness_data = resp.json()
            expected_wit_pub = get_configured_witness_public_key()
            receipt_pub = witness_data.get("witness_public_key_hex", "")
            receipt_sig = witness_data.get("witness_signature_hex", "")
            receipt_hash = witness_data.get("receipt_hash", "")
            accepted_at_str = witness_data.get("accepted_at", "")

            if expected_wit_pub and receipt_pub != expected_wit_pub:
                item.delivery_status = "FAILED"
                item.next_retry_at = None
                item.last_error = "Witness receipt public key does not match configured WITNESS_PUBLIC_KEY_HEX."
                db.add(
                    AuditEvent(
                        event_type="WITNESS_RECEIPT_INVALID",
                        record_number=f"CP-{item.checkpoint_seq}",
                        actor="Witness Retry Queue",
                        details=item.last_error,
                        merkle_root=item.merkle_root,
                    )
                )
                db.commit()
                db.refresh(item)
                return None

            if not verify_witness_receipt(
                log_id=item.log_id,
                checkpoint_seq=item.checkpoint_seq,
                tree_size=item.tree_size,
                merkle_root=item.merkle_root,
                checkpoint_hash=item.checkpoint_hash,
                accepted_at=accepted_at_str,
                receipt_hash=receipt_hash,
                witness_signature_hex=receipt_sig,
                witness_public_key_hex=receipt_pub,
            ):
                item.delivery_status = "FAILED"
                item.next_retry_at = None
                item.last_error = "Witness acceptance receipt Ed25519 signature verification failed."
                db.add(
                    AuditEvent(
                        event_type="WITNESS_RECEIPT_INVALID",
                        record_number=f"CP-{item.checkpoint_seq}",
                        actor="Witness Retry Queue",
                        details=item.last_error,
                        merkle_root=item.merkle_root,
                    )
                )
                db.commit()
                db.refresh(item)
                return None

            item.delivery_status = "WITNESSED"
            item.witnessed_at = utc_now()
            item.next_retry_at = None
            item.last_error = None
            db.add(
                AuditEvent(
                    event_type="CHECKPOINT_WITNESSED",
                    record_number=f"CP-{item.checkpoint_seq}",
                    actor="Witness Retry Queue",
                    details=(
                        f"Checkpoint #{item.checkpoint_seq} (tree_size={item.tree_size}) "
                        f"accepted by witness ({witness_data.get('consistency_mode', 'VERIFIED')})."
                    ),
                    merkle_root=item.merkle_root,
                )
            )
            db.commit()
            db.refresh(item)
            return witness_data

        # Permanent rejection by witness (400 / 401 / 403 / 409)
        if resp.status_code in (400, 401, 403, 409):
            try:
                detail = resp.json().get("detail", f"Witness rejected with HTTP {resp.status_code}")
            except Exception:
                detail = f"Witness rejected with HTTP {resp.status_code}"
            item.delivery_status = "FAILED"
            item.next_retry_at = None
            item.last_error = detail
            db.add(
                AuditEvent(
                    event_type="CHECKPOINT_WITNESS_FAILED",
                    record_number=f"CP-{item.checkpoint_seq}",
                    actor="Witness Retry Queue",
                    details=f"Checkpoint #{item.checkpoint_seq} rejected by witness: {detail}",
                    merkle_root=item.merkle_root,
                )
            )
            db.commit()
            db.refresh(item)
            return None

        raise RuntimeError(f"Witness returned HTTP {resp.status_code}")

    except Exception as exc:
        delay = min(
            settings.WITNESS_RETRY_BASE_SECONDS * (2 ** max(item.attempt_count - 1, 0)),
            settings.WITNESS_RETRY_MAX_SECONDS,
        )
        item.last_error = f"Witness unreachable: {exc}"
        if item.attempt_count >= item.max_attempts:
            item.delivery_status = "FAILED"
            item.next_retry_at = None
        else:
            item.delivery_status = "RETRYING"
            item.next_retry_at = utc_now() + timedelta(seconds=delay)

        db.add(
            AuditEvent(
                event_type="CHECKPOINT_WITNESS_RETRY_SCHEDULED"
                if item.delivery_status == "RETRYING"
                else "CHECKPOINT_WITNESS_FAILED",
                record_number=f"CP-{item.checkpoint_seq}",
                actor="Witness Retry Queue",
                details=f"Checkpoint #{item.checkpoint_seq} attempt {item.attempt_count}: {item.last_error}",
                merkle_root=item.merkle_root,
            )
        )
        db.commit()
        db.refresh(item)
        return None


def process_pending_queue(
    db: Session,
    force_all: bool = False,
    post_fn: Optional[Callable[[str, dict], httpx.Response]] = None,
) -> dict:
    """
    Process pending/retrying (or failed if force_all=True) checkpoints in strict
    ascending checkpoint_seq order. Stops on the first non-witnessed item to preserve order.
    """
    statuses = ("PENDING", "RETRYING", "FAILED") if force_all else ("PENDING", "RETRYING")
    items = (
        db.query(WitnessDeliveryQueue)
        .filter(WitnessDeliveryQueue.delivery_status.in_(statuses))
        .order_by(asc(WitnessDeliveryQueue.checkpoint_seq))
        .all()
    )

    now = utc_now()
    attempted = 0
    witnessed = 0
    last_witness_data = None

    for item in items:
        next_at = _ensure_utc(item.next_retry_at)
        if not force_all and next_at is not None and next_at > now:
            # Earlier item is waiting for backoff; stop to preserve strict sequence order
            break

        attempted += 1
        res = deliver_queue_item(db, item, post_fn=post_fn)
        if item.delivery_status == "WITNESSED":
            witnessed += 1
            last_witness_data = res
        else:
            # Preserve strict checkpoint_seq ordering: do not deliver later checkpoints
            break

    return {
        "attempted": attempted,
        "witnessed": witnessed,
        "last_witness_data": last_witness_data,
    }
