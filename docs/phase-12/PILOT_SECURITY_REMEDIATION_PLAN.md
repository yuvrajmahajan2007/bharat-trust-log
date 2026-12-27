# Pilot Security Remediation Plan

> **Accuracy Notice:** Every item below reflects its **actual current status** in the repository (`OPEN` — not yet implemented). No remediation is claimed as implemented unless already verified in code and tests.

---

## Priority 1 — `SEC-01`: Officer Authentication & RBAC
- **Current Status:** **IMPLEMENTED & TESTED LOCALLY (Local `scrypt` + `AuthSession` RBAC; Future Departmental SSO/OIDC Still Required).** Protected `POST /records`, `GET /records/department/protected`, `GET/POST/PATCH /users`, `POST /checkpoints/sync`, `POST /checkpoints/retry`, and `POST /demo/reset` with least-privilege RBAC and department/tenant ownership checks.
- **Remaining Work:** Integrate departmental OIDC/SSO or mTLS identity provider before any departmental pilot.
- **Validation Evidence Observed:** `tests/test_auth_and_rbac.py` (7/7 passed) + full `45/45` pytest suite passed; `next build` exited 0.
- **Acceptance Criteria (for Production Pilot):** Departmental SSO/OIDC integrated and signed off in security audit.

## Priority 2 — `SEC-02`: Separate Authority & Witness Hosts with HTTPS
- **Current Status:** **PREPARED & LOCAL TLS-TESTED (Two-Host / Docker Deployment Still OPEN).** Added separate `deploy/docker-compose.authority.yml`, `deploy/docker-compose.witness.yml`, `deploy/Caddyfile.witness`, `deploy/validate_two_host.py`, `WITNESS_TLS_CA_BUNDLE` verification, production HTTP/localhost rejection, and fail-closed Witness key check.
- **Remaining Work:** Provision two separate hosts/VMs with PostgreSQL 16 and TLS certificates, deploy both Compose stacks, and execute `deploy/validate_two_host.py` + end-to-end tests across hosts.
- **Validation Evidence Observed:** `tests/test_two_host_https.py` (5/5 passed: production URL guards, CA bundle verification, fail-closed Witness key, real local HTTPS cert acceptance, untrusted & expired cert rejection).
- **Acceptance Criteria:** Witness operates on a separate administrative host over HTTPS with firewall allowlisting.

## Priority 3 — `SEC-04`: Persistent Nonce & Replay Protection
- **Current Status:** **IMPLEMENTED & TESTED LOCALLY (SQLite; Not Yet Validated in Production PostgreSQL or Independently Audited).** Replaced in-memory `_SEEN_NONCES` with `WitnessUsedNonce` (`witness_used_nonces` table in `witness/models.py`) and atomic `verify_hmac_headers_persistent` (`service_auth.py`).
- **Remaining Work:** Validate concurrent atomic inserts and cleanup under PostgreSQL 16 in the two-host sandbox and include in the third-party security audit.
- **Validation Evidence Observed:** `tests/test_persistent_nonce.py` (6/6 passed: first-use, duplicate rejection, 4-thread concurrency, restart persistence, expired cleanup, invalid timestamps, fail-closed `503` on DB error).
- **Acceptance Criteria (for Production Pilot):** Verified under PostgreSQL 16 and signed off in security audit.

## Priority 4 — `SEC-05`: PostgreSQL & KMS/HSM Key Custody
- **Current Status:** **PREPARED LOCALLY (SQLite + LocalDevKeyProvider Tested; Live PostgreSQL & External KMS/HSM Still OPEN).** Added PostgreSQL pooling config (`database.py`), Alembic baseline migration (`0001_initial_schema.py`), `KeyProvider` interface (`LocalDevKeyProvider` + `ExternalKmsHsmAdapter`), `signing_key_id` on checkpoints, and `GET /api/v1/audit/keys`.
- **Remaining Work:** Run `alembic upgrade head` and `test_postgresql_live_migration_and_write` against a live PostgreSQL 16 instance (`TEST_POSTGRES_URL`), and implement a concrete KMS/HSM adapter for the target cloud/government HSM.
- **Validation Evidence Observed:** `tests/test_postgresql_and_key_management.py` (7 passed on SQLite, 1 PostgreSQL test cleanly skipped because PostgreSQL/Docker is not installed locally).
- **Acceptance Criteria:** Live PostgreSQL 16 validated and real KMS/HSM provider configured and audited.

## Priority 5 — `SEC-06`: Mutual TLS (mTLS) Transport
- **Current Status:** **IN PROGRESS (mTLS Foundation Implemented & Locally Tested; Two-Host PKI Still OPEN).** Authority `SSLContext` (`WITNESS_TLS_CA_BUNDLE`, `AUTHORITY_TLS_CERT_PATH`, `AUTHORITY_TLS_KEY_PATH`, `WITNESS_TLS_EXPECTED_IDENTITY`) and Witness client-cert / authenticated reverse-proxy header validation (`WITNESS_MTLS_REQUIRED`, `WITNESS_PROXY_SHARED_SECRET`, `TRUSTED_AUTHORITY_CERT_IDENTITY`) implemented alongside HMAC-SHA256 + persistent nonces.
- **Required Work:** Provision internal PKI certificates on two separate hosts and validate Caddy/Nginx mTLS termination end-to-end.
- **Dependencies:** Internal PKI / certificate authority for service certificates and two-host deployment (`SEC-02`).
- **Validation Evidence Required:** Multi-host connection test with provisioned PKI certificates confirming requests without a valid Authority client certificate are rejected at TLS handshake.
- **Acceptance Criteria:** Both transport-layer (mTLS) and application-layer (Ed25519 + HMAC) authentication enforced across separate hosts.

## Priority 6 — `SEC-03`: RFC 9162 Compact Consistency Proofs
- **Current Status:** **IMPLEMENTED & LOCALLY TESTED (Legacy Epoch Compatibility Preserved; Independent Audit OPEN).** Added RFC 9162 unbalanced `MTH`, `SUBPROOF` consistency generation, `verify_rfc9162_consistency_proof`, Witness compact verification (`RFC9162_CONSISTENCY_VERIFIED` / `PREFIX_AND_RFC9162_VERIFIED`), and `GET /api/v1/audit/consistency`, while preserving legacy padded `compute_merkle_root` so existing live demo signatures/checkpoints remain valid.
- **Required Work:** Optional primary-root cutover in a new `log_id` trust epoch if retiring legacy padded roots, plus independent cryptographic audit.
- **Dependencies:** New `log_id` trust epoch if replacing primary `merkle_root` field.
- **Validation Evidence Required:** RFC 9162 reference vectors, exhaustive `0 <= m <= n <= 16` proof checks, and Witness tamper/fork rejection tests (`tests/test_rfc9162_consistency.py`).
- **Acceptance Criteria:** Witness verifies `O(log N)` append-only consistency proofs without requiring full `leaf_hashes`, and rejects tampered proofs/forks with `HIGH` alerts.
