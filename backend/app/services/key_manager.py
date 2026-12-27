import json
import os
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from app.services.crypto import get_key_fingerprint


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class KeyMetadata:
    """Public, non-secret metadata describing a cryptographic signing key version."""

    key_id: str
    version: int
    role: Literal["AUTHORITY", "WITNESS"]
    public_key_hex: str
    fingerprint: str
    status: Literal["ACTIVE", "RETIRED"]
    provider: str
    created_at: str
    retired_at: Optional[str] = None

    def to_public_dict(self) -> dict:
        return asdict(self)


class KeyProvider(ABC):
    """Provider-independent Ed25519 key management interface (Local Dev or KMS/HSM)."""

    @abstractmethod
    def get_active_key_id(self) -> str: ...

    @abstractmethod
    def get_public_key_hex(self, key_id: Optional[str] = None) -> str: ...

    @abstractmethod
    def get_key_metadata(self, key_id: Optional[str] = None) -> KeyMetadata: ...

    @abstractmethod
    def list_public_keys(self) -> List[KeyMetadata]: ...

    @abstractmethod
    def sign_digest(
        self, digest_hex: str, key_id: Optional[str] = None
    ) -> Tuple[str, str, str]:
        """Sign digest_hex; return (signature_hex, public_key_hex, key_id)."""

    @abstractmethod
    def verify_digest(
        self,
        digest_hex: str,
        signature_hex: str,
        key_id: Optional[str] = None,
        public_key_hex: Optional[str] = None,
    ) -> bool: ...

    @abstractmethod
    def rotate_key(self) -> KeyMetadata: ...


class LocalDevKeyProvider(KeyProvider):
    """
    Local-development Ed25519 key provider with key versioning & rotation.
    RESTRICTED TO DEVELOPMENT/TESTING — NOT AN HSM.
    """

    def __init__(
        self,
        role: Literal["AUTHORITY", "WITNESS"],
        keystore_path: Path,
        legacy_single_key_path: Optional[Path] = None,
        env_private_key_hex: str = "",
        app_env: str = "development",
    ) -> None:
        self.role = role
        self.keystore_path = keystore_path
        self.legacy_single_key_path = legacy_single_key_path
        self.env_private_key_hex = env_private_key_hex.strip()
        self.app_env = app_env
        self._ensure_initialized()

    def _prefix(self) -> str:
        return "auth-ed25519" if self.role == "AUTHORITY" else "witness-ed25519"

    def _write_store(self, data: dict) -> None:
        self.keystore_path.parent.mkdir(parents=True, exist_ok=True)
        self.keystore_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        try:
            os.chmod(self.keystore_path, 0o600)
        except OSError:
            pass

    def _ensure_initialized(self) -> None:
        if self.env_private_key_hex:
            return
        if self.app_env == "production":
            raise RuntimeError(
                f"LocalDevKeyProvider cannot auto-generate {self.role} keys in production."
            )
        if self.keystore_path.exists():
            return

        # Adopt existing legacy single-key file if present so live demo signatures remain valid
        if self.legacy_single_key_path and self.legacy_single_key_path.exists():
            legacy = json.loads(self.legacy_single_key_path.read_text(encoding="utf-8"))
            priv_hex = legacy["private_key_hex"]
            pub_hex = legacy["public_key_hex"]
        else:
            priv = ed25519.Ed25519PrivateKey.generate()
            priv_hex = priv.private_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PrivateFormat.Raw,
                encryption_algorithm=serialization.NoEncryption(),
            ).hex()
            pub_hex = priv.public_key().public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw,
            ).hex()

        key_id = f"{self._prefix()}-v1"
        self._write_store(
            {
                "active_key_id": key_id,
                "keys": {
                    key_id: {
                        "key_id": key_id,
                        "version": 1,
                        "role": self.role,
                        "private_key_hex": priv_hex,
                        "public_key_hex": pub_hex,
                        "status": "ACTIVE",
                        "created_at": _utc_iso(),
                        "retired_at": None,
                    }
                },
            }
        )

    def _load_store(self) -> dict:
        if self.env_private_key_hex:
            priv = ed25519.Ed25519PrivateKey.from_private_bytes(
                bytes.fromhex(self.env_private_key_hex)
            )
            pub_hex = priv.public_key().public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw,
            ).hex()
            key_id = f"{self._prefix()}-env-v1"
            return {
                "active_key_id": key_id,
                "keys": {
                    key_id: {
                        "key_id": key_id,
                        "version": 1,
                        "role": self.role,
                        "private_key_hex": self.env_private_key_hex,
                        "public_key_hex": pub_hex,
                        "status": "ACTIVE",
                        "created_at": _utc_iso(),
                        "retired_at": None,
                    }
                },
            }
        self._ensure_initialized()
        return json.loads(self.keystore_path.read_text(encoding="utf-8"))

    def get_active_key_id(self) -> str:
        return self._load_store()["active_key_id"]

    def get_key_metadata(self, key_id: Optional[str] = None) -> KeyMetadata:
        store = self._load_store()
        target_id = key_id or store["active_key_id"]
        entry = store["keys"].get(target_id)
        if not entry:
            raise KeyError(f"Unknown key_id '{target_id}'")
        return KeyMetadata(
            key_id=entry["key_id"],
            version=entry["version"],
            role=entry["role"],
            public_key_hex=entry["public_key_hex"],
            fingerprint=get_key_fingerprint(entry["public_key_hex"]),
            status=entry["status"],
            provider="local_dev",
            created_at=entry["created_at"],
            retired_at=entry.get("retired_at"),
        )

    def get_public_key_hex(self, key_id: Optional[str] = None) -> str:
        return self.get_key_metadata(key_id).public_key_hex

    def list_public_keys(self) -> List[KeyMetadata]:
        store = self._load_store()
        return [
            KeyMetadata(
                key_id=e["key_id"],
                version=e["version"],
                role=e["role"],
                public_key_hex=e["public_key_hex"],
                fingerprint=get_key_fingerprint(e["public_key_hex"]),
                status=e["status"],
                provider="local_dev",
                created_at=e["created_at"],
                retired_at=e.get("retired_at"),
            )
            for e in sorted(store["keys"].values(), key=lambda x: x["version"])
        ]

    def sign_digest(
        self, digest_hex: str, key_id: Optional[str] = None
    ) -> Tuple[str, str, str]:
        store = self._load_store()
        target_id = key_id or store["active_key_id"]
        entry = store["keys"].get(target_id)
        if not entry:
            raise KeyError(f"Unknown signing key_id '{target_id}'")
        if entry["status"] != "ACTIVE":
            raise ValueError(f"Refusing to sign with retired key '{target_id}'")

        priv = ed25519.Ed25519PrivateKey.from_private_bytes(
            bytes.fromhex(entry["private_key_hex"])
        )
        sig_hex = priv.sign(bytes.fromhex(digest_hex)).hex()
        return sig_hex, entry["public_key_hex"], target_id

    def verify_digest(
        self,
        digest_hex: str,
        signature_hex: str,
        key_id: Optional[str] = None,
        public_key_hex: Optional[str] = None,
    ) -> bool:
        pub_hex = public_key_hex
        if pub_hex is None:
            try:
                pub_hex = self.get_public_key_hex(key_id)
            except KeyError:
                return False
        try:
            pub = ed25519.Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex))
            pub.verify(bytes.fromhex(signature_hex), bytes.fromhex(digest_hex))
            return True
        except (ValueError, InvalidSignature):
            return False

    def rotate_key(self) -> KeyMetadata:
        if self.env_private_key_hex:
            raise RuntimeError("Cannot rotate env-injected static key in LocalDevKeyProvider.")
        store = self._load_store()
        now = _utc_iso()
        old_id = store["active_key_id"]
        if old_id in store["keys"]:
            store["keys"][old_id]["status"] = "RETIRED"
            store["keys"][old_id]["retired_at"] = now

        next_version = max(e["version"] for e in store["keys"].values()) + 1
        new_id = f"{self._prefix()}-v{next_version}"
        priv = ed25519.Ed25519PrivateKey.generate()
        priv_hex = priv.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        ).hex()
        pub_hex = priv.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        ).hex()
        store["active_key_id"] = new_id
        store["keys"][new_id] = {
            "key_id": new_id,
            "version": next_version,
            "role": self.role,
            "private_key_hex": priv_hex,
            "public_key_hex": pub_hex,
            "status": "ACTIVE",
            "created_at": now,
            "retired_at": None,
        }
        self._write_store(store)
        return self.get_key_metadata(new_id)


class ExternalKmsHsmAdapter(KeyProvider):
    """
    Adapter interface for future external KMS/HSM providers (AWS KMS, Azure Key Vault,
    Google Cloud KMS, or Government HSM). Not configured or active in this prototype.
    """

    def __init__(self, provider_name: str = "unconfigured-kms-hsm") -> None:
        self.provider_name = provider_name

    def _not_configured(self) -> None:
        raise NotImplementedError(
            f"External KMS/HSM provider '{self.provider_name}' is not configured in this environment."
        )

    def get_active_key_id(self) -> str:
        self._not_configured()

    def get_public_key_hex(self, key_id: Optional[str] = None) -> str:
        self._not_configured()

    def get_key_metadata(self, key_id: Optional[str] = None) -> KeyMetadata:
        self._not_configured()

    def list_public_keys(self) -> List[KeyMetadata]:
        self._not_configured()

    def sign_digest(self, digest_hex: str, key_id: Optional[str] = None) -> Tuple[str, str, str]:
        self._not_configured()

    def verify_digest(
        self,
        digest_hex: str,
        signature_hex: str,
        key_id: Optional[str] = None,
        public_key_hex: Optional[str] = None,
    ) -> bool:
        if public_key_hex:
            try:
                pub = ed25519.Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex))
                pub.verify(bytes.fromhex(signature_hex), bytes.fromhex(digest_hex))
                return True
            except (ValueError, InvalidSignature):
                return False
        self._not_configured()

    def rotate_key(self) -> KeyMetadata:
        self._not_configured()
