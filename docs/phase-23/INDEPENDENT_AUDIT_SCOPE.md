# Independent Security Audit Scope & Evidence Checklist

**Date:** 2026-12-18  
**Status:** Ready for Reviewer Engagement (No Independent Audit Performed Yet)

## 1. Review Scope
1. **Cryptography & RFC 9162:** `app/services/crypto.py`, `merkle.py`, `checkpoint.py`, `witness/service.py`, `witness/models.py` (`WitnessCheckpointRfc9162`).
2. **Authentication, RBAC & Tenant Isolation:** `app/services/auth.py`, `routes/auth.py`, `routes/records.py`, `routes/users.py`, `routes/demo.py`.
3. **Transport & Replay Protection:** `app/services/service_auth.py` (`WitnessUsedNonce`), `app/services/mtls.py`, `witness/app.py`, `deploy/Caddyfile.witness`.
4. **Database & Key Custody:** `app/core/database.py`, `alembic/versions/*`, `app/services/key_manager.py`.

## 2. Pre-Audit Evidence Package
- `docs/phase-19/SECURITY_EVIDENCE_MATRIX.md` & `INDEPENDENT_SECURITY_REVIEW_PACKAGE.md`
- `backend/tests/` (73 locally passing tests; 1 PostgreSQL test pending external DB)
- `docs/phase-23/POSTGRESQL_ACCEPTANCE_PLAN.md` & `MTLS_ACCEPTANCE_PLAN.md`
