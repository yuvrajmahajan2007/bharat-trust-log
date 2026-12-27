# Key Management Validation — Phase 22

**Date:** 2026-12-18  
**External KMS/HSM Status:** **OPEN** (No external KMS/HSM provisioned; `ExternalKmsHsmAdapter` fails closed)

## 1. Validated Local Key Management Controls (`PASSED`)
- `test_key_provider_signing_rotation_and_historical_verification` (`PASSED`)
- `test_key_rotation_retains_historical_verification_and_blocks_retired_signing` (`PASSED`)
- `test_external_kms_hsm_adapter_fails_explicitly` (`PASSED` — fails closed with `NotImplementedError`)
- `test_authority_and_witness_keys_remain_distinct` (`PASSED`)
- `test_audit_keys_endpoint_never_exposes_private_keys` (`PASSED`)

## 2. Key Lifecycle & Emergency Replacement Policy
- **Rotation:** Activate new `key_id` version; mark prior key `RETIRED` (signing blocked, public key retained for historical verification).
- **Recovery & Audit:** Quorum/M-of-N HSM key backup stored separately from DB backups; all sign/rotate operations logged to immutable KMS audit logs.
- **Emergency Replacement:** Revoke compromised `key_id` immediately, rotate to new `key_id`, update Witness `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` (or Authority `WITNESS_PUBLIC_KEY_HEX`), and initiate a new `log_id` trust epoch if required.
