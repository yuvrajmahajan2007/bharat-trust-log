# KMS / HSM Integration Readiness — Bharat Trust Log

**Date:** 2026-12-18  
**Status:** `KeyProvider` Abstraction Implemented; Real External KMS/HSM **OPEN**

## 1. Current Abstraction (`app/services/key_manager.py`)
- `KeyProvider` defines `get_active_key_id()`, `get_public_key_hex()`, `get_key_metadata()`, `list_public_keys()`, `sign_digest()`, `verify_digest()`, and `rotate_key()`.
- `LocalDevKeyProvider` is restricted to `APP_ENV != "production"` and supports versioned key rotation + historical verification.
- `ExternalKmsHsmAdapter` fails closed (`NotImplementedError`) until a real KMS/HSM SDK is wired.

## 2. Production KMS/HSM Requirements
- **Key Custody:** Non-exportable Ed25519 (or HSM-supported signing) keys generated inside FIPS 140-2/3 Level 3 HSM or cloud KMS; separate Authority and Witness key compartments.
- **Rotation & Retirement:** New `key_id` version activated for signing; retired private keys disabled for signing while retained public keys remain exported for historical verification.
- **Backup, Recovery & Audit:** HSM quorum/M-of-N key backup outside ordinary DB backups; tamper-evident KMS access logs; fail-closed outage behavior (never fall back to plaintext local keys in production).
