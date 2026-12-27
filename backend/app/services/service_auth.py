import hashlib
import hmac
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session


def compute_hmac_headers(
    secret: str,
    method: str,
    path: str,
    body_bytes: bytes = b"",
    timestamp: Optional[int] = None,
    nonce: Optional[str] = None,
) -> Dict[str, str]:
    """Build HMAC-SHA256 service-to-service authentication headers with timestamp and nonce."""
    ts = str(timestamp if timestamp is not None else int(time.time()))
    req_nonce = nonce or secrets.token_hex(16)
    body_hash = hashlib.sha256(body_bytes).hexdigest()
    canonical = f"{ts}.{req_nonce}.{method.upper()}.{path}.{body_hash}".encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
    return {
        "X-BTL-Timestamp": ts,
        "X-BTL-Nonce": req_nonce,
        "X-BTL-Signature": sig,
    }


def verify_hmac_signature_and_timestamp(
    secret: str,
    method: str,
    path: str,
    body_bytes: bytes,
    timestamp_hdr: Optional[str],
    nonce_hdr: Optional[str],
    signature_hdr: Optional[str],
    max_skew_seconds: int = 300,
) -> Tuple[bool, str]:
    """
    Validate presence of headers, timestamp skew, and HMAC-SHA256 signature.
    Never exposes the secret in error messages.
    """
    if not timestamp_hdr or not nonce_hdr or not signature_hdr:
        return False, "Missing service authentication headers."

    if len(nonce_hdr) > 128:
        return False, "Malformed authentication nonce."

    try:
        ts_val = int(timestamp_hdr)
    except ValueError:
        return False, "Malformed authentication timestamp."

    now = time.time()
    if abs(now - ts_val) > max_skew_seconds:
        return False, "Authentication timestamp outside allowed replay window."

    body_hash = hashlib.sha256(body_bytes).hexdigest()
    canonical = f"{timestamp_hdr}.{nonce_hdr}.{method.upper()}.{path}.{body_hash}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), canonical, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected, signature_hdr):
        return False, "Invalid service authentication signature."

    return True, "Authenticated"


def verify_hmac_headers_persistent(
    db: Session,
    nonce_model,
    secret: str,
    method: str,
    path: str,
    body_bytes: bytes,
    timestamp_hdr: Optional[str],
    nonce_hdr: Optional[str],
    signature_hdr: Optional[str],
    max_skew_seconds: int = 300,
) -> Tuple[bool, int, str]:
    """
    Verify HMAC-SHA256 + timestamp, then atomically persist the nonce in the database.
    Returns (ok, http_status_code, message). Fails closed on database errors.
    """
    ok, reason = verify_hmac_signature_and_timestamp(
        secret=secret,
        method=method,
        path=path,
        body_bytes=body_bytes,
        timestamp_hdr=timestamp_hdr,
        nonce_hdr=nonce_hdr,
        signature_hdr=signature_hdr,
        max_skew_seconds=max_skew_seconds,
    )
    if not ok:
        return False, 401, reason

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=max_skew_seconds)
    try:
        db.add(nonce_model(nonce=nonce_hdr, expires_at=expires_at))
        db.commit()
    except IntegrityError:
        db.rollback()
        return False, 401, "Replay detected: nonce already used."
    except SQLAlchemyError:
        db.rollback()
        return False, 503, "Replay protection store unavailable; request rejected (fail-closed)."

    # Opportunistic cleanup of expired nonces (best-effort, does not fail the valid request)
    try:
        cleanup_expired_nonces(db, nonce_model)
    except SQLAlchemyError:
        db.rollback()

    return True, 200, "Authenticated"


def cleanup_expired_nonces(db: Session, nonce_model, now: Optional[datetime] = None) -> int:
    """Delete expired nonce records from the persistent store and return count removed."""
    cutoff = now or datetime.now(timezone.utc)
    deleted = db.query(nonce_model).filter(nonce_model.expires_at < cutoff).delete()
    db.commit()
    return int(deleted or 0)
