# Phase 13 — Security Remediation Report (`SEC-04`)

**Project:** Bharat Trust Log  
**Sprint:** Security Remediation Sprint 1 — Persistent Nonce & Replay Protection (`SEC-04`)  
**Date:** 2026-12-18  
**SEC-04 Status:** **Implemented and Tested Locally (SQLite)** — Not yet validated in production PostgreSQL or independently security-audited.

---

## 1. Files Changed
- [witness/models.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/witness/models.py) — Added `WitnessUsedNonce` (`witness_used_nonces` table: `nonce` PK, indexed `expires_at`, `created_at`).
- [service_auth.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/service_auth.py) — Added `verify_hmac_signature_and_timestamp`, atomic `verify_hmac_headers_persistent` (handles `IntegrityError` -> `401` replay, `SQLAlchemyError` -> `503` fail-closed), and `cleanup_expired_nonces`.
- [witness/app.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/witness/app.py) — Removed in-memory `_SEEN_NONCES`; wired `require_service_auth` to `get_witness_db` + `verify_hmac_headers_persistent` with configurable `WITNESS_NONCE_TTL_SECONDS` (default `300`).
- [test_persistent_nonce.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/tests/test_persistent_nonce.py) — Added 6 isolated tests.
- [SECURITY_GAP_REGISTER.md](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/docs/SECURITY_GAP_REGISTER.md) & [PILOT_SECURITY_REMEDIATION_PLAN.md](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/docs/phase-12/PILOT_SECURITY_REMEDIATION_PLAN.md) — Updated `SEC-04` status.

---

## 2. Security Test Results (`tests/test_persistent_nonce.py`)
- `test_first_use_acceptance_and_duplicate_rejection` — **PASSED**
- `test_concurrent_duplicate_requests_only_one_succeeds` (4-thread `ThreadPoolExecutor`) — **PASSED**
- `test_restart_persistence_rejects_prior_nonce` (engine disposed & reopened) — **PASSED**
- `test_expired_nonce_cleanup` — **PASSED**
- `test_invalid_timestamps_and_malformed_headers_rejected` — **PASSED**
- `test_database_error_fails_closed` (`503` fail-closed) — **PASSED**

---

## 3. Full Backend & Frontend Verification
- **Backend `pytest` (`.\.venv\Scripts\python.exe -m pytest -v`):** **38 passed, 0 failed** in `11.53s` (isolated temp DBs).
- **Frontend `npm run build`:** **Exited 0** (no regressions).
- **Live Demo Data Confirmation:** Live `bharat_trust_log.db` and `witness/witness.db` were **not** reset, reseeded, or altered during testing.

---

## 4. Remaining Limitations
- Tested locally against SQLite; PostgreSQL 16 concurrency & cleanup behavior is not yet validated in a live PostgreSQL environment.
- Not yet independently security-audited.
- `SEC-01`, `SEC-02`, `SEC-03`, `SEC-05`, and `SEC-06` remain `OPEN`.
