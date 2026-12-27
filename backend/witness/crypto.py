import json
import os
from pathlib import Path
from typing import Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from app.services.crypto import get_key_fingerprint, sha256_hex

WITNESS_DEV_KEY_FILE = Path("witness/.dev_witness_ed25519_key.json")
AUTHORITY_DEV_KEY_FILE = Path(".dev_ed25519_key.json")


def load_or_create_witness_keys() -> Tuple[ed25519.Ed25519PrivateKey, ed25519.Ed25519PublicKey]:
    """Load witness Ed25519 keypair from env or persistent local dev key file."""
    env_priv = os.getenv("WITNESS_ED25519_PRIVATE_KEY_HEX", "").strip()
    if env_priv:
        priv = ed25519.Ed25519PrivateKey.from_private_bytes(bytes.fromhex(env_priv))
        return priv, priv.public_key()

    if WITNESS_DEV_KEY_FILE.exists():
        data = json.loads(WITNESS_DEV_KEY_FILE.read_text(encoding="utf-8"))
        priv = ed25519.Ed25519PrivateKey.from_private_bytes(bytes.fromhex(data["private_key_hex"]))
        return priv, priv.public_key()

    WITNESS_DEV_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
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
    WITNESS_DEV_KEY_FILE.write_text(
        json.dumps({"private_key_hex": priv_hex, "public_key_hex": pub_hex}, indent=2),
        encoding="utf-8",
    )
    return priv, pub


def get_witness_public_key_hex() -> str:
    """Return witness Ed25519 public key in hex format."""
    _, pub = load_or_create_witness_keys()
    return pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()


def get_witness_key_fingerprint() -> str:
    """Return short fingerprint of the witness Ed25519 public key."""
    return get_key_fingerprint(get_witness_public_key_hex())


def get_trusted_authority_public_key_hex() -> Optional[str]:
    """
    Return the trusted authority Ed25519 public key configured for the witness.
    In development mode, falls back to reading public_key_hex from local dev key file if present.
    """
    configured = os.getenv("TRUSTED_AUTHORITY_PUBLIC_KEY_HEX", "").strip()
    if configured:
        return configured

    if os.getenv("WITNESS_ENV", "development") != "production" and AUTHORITY_DEV_KEY_FILE.exists():
        data = json.loads(AUTHORITY_DEV_KEY_FILE.read_text(encoding="utf-8"))
        return data.get("public_key_hex")

    return None


def canonical_receipt_payload(
    log_id: str,
    checkpoint_seq: int,
    tree_size: int,
    merkle_root: str,
    checkpoint_hash: str,
    accepted_at: str,
    witness_public_key_hex: str,
) -> str:
    """Build deterministic JSON payload for witness acceptance receipts."""
    payload = {
        "log_id": log_id,
        "checkpoint_seq": checkpoint_seq,
        "tree_size": tree_size,
        "merkle_root": merkle_root,
        "checkpoint_hash": checkpoint_hash,
        "accepted_at": accepted_at,
        "witness_public_key_hex": witness_public_key_hex,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sign_witness_receipt(
    log_id: str,
    checkpoint_seq: int,
    tree_size: int,
    merkle_root: str,
    checkpoint_hash: str,
    accepted_at: str,
) -> Tuple[str, str, str]:
    """Sign a witness acceptance receipt with the witness's own Ed25519 private key."""
    priv, pub = load_or_create_witness_keys()
    pub_hex = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    receipt_hash = sha256_hex(
        canonical_receipt_payload(
            log_id=log_id,
            checkpoint_seq=checkpoint_seq,
            tree_size=tree_size,
            merkle_root=merkle_root,
            checkpoint_hash=checkpoint_hash,
            accepted_at=accepted_at,
            witness_public_key_hex=pub_hex,
        )
    )
    sig_hex = priv.sign(bytes.fromhex(receipt_hash)).hex()
    return receipt_hash, sig_hex, pub_hex


def verify_witness_receipt(
    log_id: str,
    checkpoint_seq: int,
    tree_size: int,
    merkle_root: str,
    checkpoint_hash: str,
    accepted_at: str,
    receipt_hash: str,
    witness_signature_hex: str,
    witness_public_key_hex: str,
) -> bool:
    """Verify a witness acceptance receipt hash and Ed25519 signature."""
    try:
        expected_hash = sha256_hex(
            canonical_receipt_payload(
                log_id=log_id,
                checkpoint_seq=checkpoint_seq,
                tree_size=tree_size,
                merkle_root=merkle_root,
                checkpoint_hash=checkpoint_hash,
                accepted_at=accepted_at,
                witness_public_key_hex=witness_public_key_hex,
            )
        )
        if expected_hash != receipt_hash:
            return False
        pub = ed25519.Ed25519PublicKey.from_public_bytes(bytes.fromhex(witness_public_key_hex))
        pub.verify(bytes.fromhex(witness_signature_hex), bytes.fromhex(receipt_hash))
        return True
    except (ValueError, InvalidSignature):
        return False
