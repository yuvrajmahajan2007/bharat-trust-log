# Bharat Trust Log — Project Features & Evidence Matrix

Maps every major implemented capability to its source implementation and observed verification evidence.

| Feature | Implementation Location | Verification Evidence |
|---|---|---|
| **SHA-256 Canonical Hashing & Hash Chaining** | `backend/app/services/crypto.py`, `backend/app/services/integrity.py` | `backend/tests/test_tampering_detection.py` (`HASH_TAMPERING_DETECTED`, `CHAIN_LINK_MISMATCH`), `test_sprint5_security_demo.py` |
| **Ed25519 Signing & `KeyProvider` Rotation** | `backend/app/services/crypto.py`, `backend/app/services/key_provider.py` | `backend/tests/test_postgresql_and_key_management.py` (historical verification retained, retired key blocked from signing) |
| **Merkle Tree Inclusion & RFC 9162 `SUBPROOF` Consistency** | `backend/app/services/merkle.py`, `/api/v1/audit/consistency` | `backend/tests/test_rfc9162_consistency.py`, `test_sprint3_consistency_and_certificate.py`; live `7 -> 9` (`VALID`, `proof_len=5`) |
| **Independent Witness & Signed Receipts** | `backend/witness/app.py`, `backend/witness/service.py`, `backend/witness/crypto.py` | `backend/tests/test_witness_and_checkpoints.py`, `test_remote_witness_security.py`; live `seq=10`, `tree_size=9`, `receipt_verified=True` |
| **Rollback & Split-View Detection (`409 Conflict`)** | `backend/witness/service.py` | `backend/tests/test_witness_and_checkpoints.py`, `test_sprint5_security_demo.py` (`409` on lower `tree_size` and conflicting root) |
| **Persistent Retry Queue & Offline Resilience** | `backend/app/services/retry_queue.py`, `witness_delivery_queue` | `backend/tests/test_retry_queue.py`, `test_witness_resilience.py` |
| **Persistent Nonce Replay Protection** | `backend/app/services/service_auth.py`, `WitnessUsedNonce` | `backend/tests/test_persistent_nonce.py` (concurrent duplicate rejection, restart persistence, fail-closed DB errors) |
| **Zero-Trust Offline Proof Bundle & WebCrypto Verifier** | `GET /api/v1/records/{id}/proof-bundle`, `frontend/src/lib/offlineVerifier.ts`, `/verify` | `backend/tests/test_proof_bundle.py`, `frontend/tests/offlineVerifier.test.mjs` (`9/9` passed), live `9/9` bundles verified `VALID` |
| **Privacy-Preserving Public Redaction** | `backend/app/schemas/record.py`, `backend/app/api/routes/records.py` | `backend/tests/test_sprint2_privacy_redaction.py`, `pre_demo_healthcheck.py` (`public_redacted=True`) |
| **Officer Authentication & 3-Role RBAC** | `backend/app/services/auth.py`, `/api/v1/auth/*`, `/login`, `/department` | `backend/tests/test_auth_and_rbac.py`, `test_phase19_adversarial_consolidation.py` |
| **Bilingual English / Hindi UI & QR Verification Helper** | `frontend/src/lib/i18n.tsx`, `frontend/src/lib/i18nDict.ts`, `/verify` | `frontend/tests/sprint4BilingualAndQr.test.mjs`, `npm run build` |
| **Printable Verified Certificate & Linked Amendments** | `frontend/src/app/verify/page.tsx`, `backend/app/api/routes/records.py` | `backend/tests/test_api.py`, `test_sprint3_consistency_and_certificate.py` |
| **mTLS & Two-Host HTTPS Readiness** | `backend/app/services/mtls.py`, `backend/app/core/config.py` | `backend/tests/test_mtls.py`, `backend/tests/test_two_host_https.py` (local TLS/mTLS tests; not yet two physical hosts) |
| **Performance Benchmarks** | `backend/tests/benchmark_sprint5.py` | `docs/hackathon/SPRINT_5_PERFORMANCE_BENCHMARK_REPORT.md` (`0.020 ms` Merkle, `0.695 ms` dual Ed25519, `6.911 ms` verify) |
