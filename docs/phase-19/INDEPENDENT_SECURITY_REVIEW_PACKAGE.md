# Independent Security Review Package — Bharat Trust Log

**Document Status:** Pre-Audit Prototype Readiness Package (Not Certified / Not Audited / Production NO-GO)  
**Date:** 2026-12-18  

---

## 1. System Architecture & Trust Boundaries
1. **Citizen / Public Verifier Zone:** Untrusted browser clients (`Next.js` frontend) calling `POST /api/v1/verify`, `GET /api/v1/audit/summary`, `GET /api/v1/audit/consistency`, and `GET /api/v1/audit/keys`. No private keys or secrets are accessible.
2. **Departmental Authority Zone (`app/main.py`):** Authenticated officers (`ISSUING_OFFICER`, `DEPARTMENT_ADMIN`) and `AUDITOR` roles authenticate via `AuthSession` (`scrypt` + `HttpOnly` cookie / Bearer token). Mutating endpoints enforce RBAC and `user.department` tenant checks.
3. **Authority-to-Witness Boundary:** Crosses untrusted network in two-host deployments. Protected by **defense-in-depth**: HTTPS + mTLS (`WITNESS_TLS_CA_BUNDLE`, `AUTHORITY_TLS_CERT_PATH`, `WITNESS_TLS_EXPECTED_IDENTITY`), HMAC-SHA256 (`X-BTL-Timestamp`, `X-BTL-Nonce`, `X-BTL-Signature`), persistent DB nonce replay protection (`WitnessUsedNonce`), Ed25519 Authority checkpoint signatures, and Ed25519 Witness acceptance receipts.
4. **Independent Witness Zone (`witness/app.py`):** Separate process, separate database (`witness.db` / `witness_pg_data`), separate Ed25519 keypair, and pinned `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` + `TRUSTED_AUTHORITY_CERT_IDENTITY`.

---

## 2. Data-Flow & Threat Model
- **Silent Record Alteration / Deletion:** Mitigated by `previous_hash` chain linkage, canonical SHA-256 `document_hash`, Ed25519 signatures, and full-log scanner (`run_full_log_integrity_audit`).
- **Log Rollback / Tail Truncation / Split-View:** Mitigated by monotonic `checkpoint_seq` & `tree_size` persisted independently by the Witness, plus `WitnessDeliveryQueue` retry ordering.
- **Silent History Fork:** Mitigated by `PREFIX_ROOT_VERIFIED` (when `leaf_hashes` are sent) and RFC 9162 `SUBPROOF` consistency verification (`RFC9162_CONSISTENCY_VERIFIED` / `PREFIX_AND_RFC9162_VERIFIED`).
- **Replay & Spoofed Proxy Headers:** Mitigated by `WitnessUsedNonce` atomic primary-key insert + `X-BTL-Proxy-Secret` constant-time verification when `WITNESS_TRUST_PROXY_MTLS_HEADERS=true`.
- **Out-of-Scope / Unsolved Threats in Current Prototype:** Factual falsity of an authorized officer's issuance, compromised host OS/local dev keystore, same-machine demo deployment, and absence of external KMS/HSM.

---

## 3. Cryptographic Construction Inventory
- **Record Commitments:** Canonical JSON (`sort_keys=True`, `separators=(",", ":")`) -> SHA-256 (`document_hash`) -> Ed25519 signature (`signature_hex`).
- **Legacy Merkle Tree (Preserved for Existing Epoch):** Domain-separated SHA-256 (`0x00 || leaf`, `0x01 || left || right`) with odd-node duplication (`compute_merkle_root`, `get_inclusion_proof`).
- **RFC 9162 Merkle Tree & Consistency Proofs:** Unbalanced binary `MTH` (`compute_rfc9162_root`), `SUBPROOF` (`generate_rfc9162_consistency_proof`), and `verify_rfc9162_consistency_proof`.
- **Transport Auth:** HMAC-SHA256 over `ts.nonce.METHOD.path.sha256(body)` + TLS 1.2+ mTLS.
- **Password Hashing:** `hashlib.scrypt` (`N=16384, r=8, p=1`, 16-byte random salt).

---

## 4. Key-Management & Deployment Assumptions
- Local development uses `LocalDevKeyProvider` JSON keystores (restricted to `APP_ENV != "production"`). Production requires wiring `ExternalKmsHsmAdapter` to a real KMS/HSM.
- Separate Authority and Witness hosts (`deploy/docker-compose.authority.yml`, `deploy/docker-compose.witness.yml`, `deploy/Caddyfile.witness`) with PostgreSQL 16 and internal PKI have **not** yet been deployed or tested on this workstation.

---

## 5. Known Limitations & Suggested Independent Review Scope
1. **Live PostgreSQL 16 (`SEC-05`):** Alembic and pooling code exist, but live PostgreSQL execution was skipped locally.
2. **Two-Host / Caddy mTLS (`SEC-02`, `SEC-06`):** Templates and local `ssl.SSLContext` tests exist, but multi-host deployment was not executed.
3. **Witness Schema Compatibility (`SEC-03`):** `WitnessedCheckpoint` does not yet store `rfc9162_root` as a DB column; pure-compact mode without `leaf_hashes` relies on `prior_rfc9162_root` in the submission until a new trust epoch / schema migration.
4. **Recommended Review Scope:** Cryptography & Merkle epoch transition (`merkle.py`, `witness/service.py`), authentication & tenant isolation (`auth.py`, `records.py`), replay & proxy mTLS boundaries (`service_auth.py`, `mtls.py`, `witness/app.py`), and PostgreSQL + KMS/HSM readiness.
