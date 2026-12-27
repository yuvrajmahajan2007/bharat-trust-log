# Sprint 5 — Security Evidence Matrix (INCURSION 2027)

**Project:** Bharat Trust Log  
**Scope:** Verifiable security controls, isolated attack simulations, and honest production-readiness boundaries.

---

## 1. Security Demonstration Matrix

All attack simulations run against isolated temporary databases and disposable fixtures—never against the 9-record live demo database.

| # | Attack / Failure Scenario | Mechanism Tested | Expected Outcome | Observed Outcome | Evidence Source |
|---|---|---|---|---|---|
| 1 | **Record Data Tampering** | Direct DB mutation of `document_data` without re-signing or re-hashing | Integrity scanner detects `HASH_TAMPERING_DETECTED` and marks `COMPROMISED` | **PASS** — `HASH_TAMPERING_DETECTED` alert raised | `backend/tests/test_sprint5_security_demo.py`, `backend/tests/test_tampering_detection.py` |
| 2 | **Invalid Ed25519 Signature** | Flip byte/hex in `ed25519_signature` | Signature verification returns `False`; scanner flags `INVALID_ED25519_SIGNATURE` | **PASS** — Rejected (`False`) | `backend/tests/test_sprint5_security_demo.py` |
| 3 | **Merkle Inclusion Proof Tampering** | Flip hex digit in Merkle sibling hash | `verify_inclusion_proof` returns `False` | **PASS** — Rejected (`False`) | `backend/tests/test_sprint5_security_demo.py` |
| 4 | **Invalid Checkpoint Signature** | Corrupt Authority checkpoint signature | Witness / verifier rejects checkpoint signature | **PASS** — Rejected (`False`) | `backend/tests/test_sprint5_security_demo.py`, `backend/tests/test_witness_and_checkpoints.py` |
| 5 | **Witness Receipt Validation Failure** | Corrupt Witness Ed25519 acceptance receipt signature | Authority `verify_witness_receipt` returns `False` | **PASS** — Rejected (`False`) | `backend/tests/test_sprint5_security_demo.py` |
| 6 | **Log Rollback Attack** | Authority presents older `tree_size=1` after Witness accepted `tree_size=2` | Witness rejects with HTTP `409 Conflict` (`ROLLBACK_DETECTED`) | **PASS** — Rejected (`409`) | `backend/tests/test_sprint5_security_demo.py` |
| 7 | **Split-View / Fork Attack** | Rewritten leaf `0` at same `tree_size=2` producing different Merkle root | Witness rejects conflicting root with HTTP `409 Conflict` | **PASS** — Rejected (`409`) | `backend/tests/test_sprint5_security_demo.py` |
| 8 | **RFC 9162 Consistency Violation** | Modified proof nodes, wrong roots, or inconsistent subproofs | RFC 9162 `verify_consistency_proof` rejects proof | **PASS** — Rejected | `backend/tests/test_rfc9162_consistency.py` |
| 9 | **Offline Verification Missing Trust Anchors** | Browser WebCrypto verifier receives `.btl-proof.json` without trusted Authority/Witness keys | Verifier returns `INCOMPLETE_OR_UNTRUSTED` (never `VALID`) | **PASS** — Tested in `offlineVerifier.test.mjs` | `frontend/tests/offlineVerifier.test.mjs` |
| 10 | **Public API PII Redaction** | Public `GET /api/v1/records*` and proof-bundle endpoints queried unauthenticated | `recipient_name` masked/redacted; full data requires authenticated officer role | **PASS** — Tested in `test_sprint2_privacy_redaction.py` | `backend/tests/test_sprint2_privacy_redaction.py` |
| 11 | **Replay Attack on Witness Sync** | Reusing an already-seen HMAC nonce | Persistent DB nonce store rejects replay (`401`/`409`) | **PASS** — Tested in `test_persistent_nonce.py` | `backend/tests/test_persistent_nonce.py` |

---

## 2. What Cryptographic Verification Proves vs. Does Not Prove

| Proves (Cryptographic Integrity) | Does NOT Prove (External Governance) |
|---|---|
| Exact byte-for-byte integrity of committed record data since signing (`SHA-256`). | Factual truth of the underlying document contents at issuance time. |
| Authenticity of signature relative to the configured Authority Ed25519 public key. | Official government legal certification or statutory validity. |
| Inclusion of the record in an append-only Merkle tree (`Merkle Inclusion Proof`). | That a physically separate production Witness host is deployed (local demo runs both on localhost). |
| Append-only continuity between checkpoints (`RFC 9162` consistency + Witness receipt). | Departmental SSO/OIDC (e.g., e-Pramaan) or hardware KMS/HSM custody (currently local key provider). |

---

## 3. Known Limitations & External Production Blockers

1. **PostgreSQL 16 Live Validation:** Migrations are written and tested structurally, but `test_postgresql_live_migration_and_write` skips locally because PostgreSQL 16 / Docker is not installed on this workstation.
2. **Two-Host mTLS Deployment:** Code and config support mTLS and separate `WITNESS_BASE_URL`, but live two-host cross-network validation requires two separate machines/containers.
3. **KMS/HSM Custody:** `KeyProvider` abstraction is implemented; production requires binding to an external KMS/HSM rather than local key files.
4. **Departmental SSO/OIDC:** Local Argon2/bcrypt RBAC is implemented; government pilot requires OIDC/SSO integration.
