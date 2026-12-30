from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from app.core.config import get_settings

DEV_KEY_FILE = Path(".dev_ed25519_key.json")


def sha256_hex(data: bytes | str) -> str:
    """Compute SHA-256 hex digest of bytes or UTF-8 string."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def canonical_record_payload(
    record_number: str,
    log_index: int,
    title: str,
    department: str,
    category: str,
    issued_by: str,
    recipient_name: str | None,
    summary: str,
    metadata: Dict[str, Any],
    previous_hash: str,
    record_action: str = "ISSUED",
    version: int = 1,
    parent_record_number: str | None = None,
    commitment_salt: str = "",
    claimed_issue_date: Optional[date | str] = None,
) -> str:
    """Build deterministic JSON representation for hashing a government record."""
    payload: Dict[str, Any] = {
        "record_number": record_number,
        "log_index": log_index,
        "title": title,
        "department": department,
        "category": category,
        "issued_by": issued_by,
        "recipient_name": recipient_name or "",
        "summary": summary,
        "metadata": metadata,
        "previous_hash": previous_hash,
        "record_action": record_action,
        "version": version,
        "parent_record_number": parent_record_number or "",
        "commitment_salt": commitment_salt,
    }
    if isinstance(claimed_issue_date, date):
        payload["claimed_issue_date"] = claimed_issue_date.isoformat()
    elif isinstance(claimed_issue_date, str) and claimed_issue_date.strip():
        payload["claimed_issue_date"] = claimed_issue_date.strip()
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _load_or_create_dev_keys() -> Tuple[ed25519.Ed25519PrivateKey, ed25519.Ed25519PublicKey]:
    settings = get_settings()
    if settings.ED25519_PRIVATE_KEY_HEX:
        priv = ed25519.Ed25519PrivateKey.from_private_bytes(
            bytes.fromhex(settings.ED25519_PRIVATE_KEY_HEX)
        )
        return priv, priv.public_key()

    if DEV_KEY_FILE.exists():
        data = json.loads(DEV_KEY_FILE.read_text(encoding="utf-8"))
        priv = ed25519.Ed25519PrivateKey.from_private_bytes(bytes.fromhex(data["private_key_hex"]))
        return priv, priv.public_key()

    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    priv_hex = priv.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    ).hex()
    pub_hex = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    DEV_KEY_FILE.write_text(
        json.dumps({"private_key_hex": priv_hex, "public_key_hex": pub_hex}, indent=2),
        encoding="utf-8",
    )
    return priv, pub


def get_key_fingerprint(public_key_hex: str) -> str:
    """Return a short non-secret SHA-256 fingerprint of an Ed25519 public key."""
    digest = sha256_hex(bytes.fromhex(public_key_hex))
    return f"{digest[:8]}:{digest[8:16]}:{digest[16:24]}:{digest[24:32]}"


def get_public_key_hex() -> str:
    """Return the active Ed25519 public key in hex format."""
    _, pub = _load_or_create_dev_keys()
    return pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()


def sign_digest_hex(digest_hex: str) -> Tuple[str, str]:
    """Sign a SHA-256 hex digest with Ed25519 and return (signature_hex, public_key_hex)."""
    priv, pub = _load_or_create_dev_keys()
    sig_bytes = priv.sign(bytes.fromhex(digest_hex))
    pub_hex = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    return sig_bytes.hex(), pub_hex


def verify_digest_signature(digest_hex: str, signature_hex: str, public_key_hex: str) -> bool:
    """Verify an Ed25519 signature over a SHA-256 hex digest."""
    try:
        pub = ed25519.Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex))
        pub.verify(bytes.fromhex(signature_hex), bytes.fromhex(digest_hex))
        return True
    except (ValueError, InvalidSignature):
        return False
