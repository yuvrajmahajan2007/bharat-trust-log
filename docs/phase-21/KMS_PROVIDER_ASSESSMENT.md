# KMS / HSM Provider Assessment — Phase 21

**Date:** 2026-12-18  
**Status:** `KeyProvider` Abstraction Ready; External KMS/HSM Integration **OPEN** (No Provider Provisioned)

## 1. Current Implementation (`app/services/key_manager.py`)
- `KeyProvider` abstract interface supports `sign_digest`, `verify_digest`, `get_active_key_id`, `get_public_key_hex`, `list_public_keys`, and `rotate_key`.
- `LocalDevKeyProvider` is restricted to `APP_ENV != "production"`.
- `ExternalKmsHsmAdapter` fails closed (`NotImplementedError`) when selected without a real backend.

## 2. Compatible Provider Options & Selection Criteria
1. **On-Premises PKCS#11 HSM (e.g., NIC / State Data Centre HSM):** Best fit for government-controlled key custody; verify Ed25519 (`CKM_EDDSA`) support or adopt ECDSA P-256 if HSM firmware lacks Ed25519.
2. **Cloud KMS (AWS KMS / Azure Key Vault / GCP Cloud KMS):** Suitable for controlled cloud sandbox pilots; requires Ed25519 or signing-algorithm alignment, IAM least-privilege policies, and CloudTrail/audit logging.
3. **Prerequisites:** Dedicated key compartments for Authority vs. Witness, M-of-N quorum backup, immutable audit logs, and automated rotation runbook.
