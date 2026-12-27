# Phase 15 — PostgreSQL Readiness & KMS/HSM Key Management Report (`SEC-05`)

**Project:** Bharat Trust Log  
**Sprint:** Security Remediation Sprint 3 — PostgreSQL + KMS/HSM Key Management (`SEC-05`)  
**Date:** 2026-12-18  
**SEC-05 Status:** **Partially Remediated (Interface & Migrations Prepared Locally; Live PostgreSQL & External KMS/HSM Still OPEN)**

---

## 1. Files Changed & Created
- [database.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/core/database.py) & [config.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/core/config.py) — Added PostgreSQL connection pooling (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`) and `KEY_PROVIDER` setting.
- [alembic.ini](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/alembic.ini), [alembic/env.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/alembic/env.py), [0001_initial_schema.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/alembic/versions/0001_initial_schema.py) — Added Alembic migration framework (`alembic==1.14.0` in `requirements.txt`).
- [key_manager.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/key_manager.py) — Added `KeyMetadata`, `KeyProvider` (ABC), `LocalDevKeyProvider` (with key versioning, rotation, retirement, historical verification, `0o600` file permissions), and `ExternalKmsHsmAdapter` (explicit `NotImplementedError` stub).
- [checkpoint.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/models/checkpoint.py), [services/checkpoint.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/checkpoint.py), [schemas/record.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/schemas/record.py), [checkpoints.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/checkpoints.py) — Added `signing_key_id` to `SignedCheckpoint` and `CheckpointResponse`.
- [audit.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/audit.py) — Added `GET /api/v1/audit/keys` (public non-secret key metadata only).
- [test_postgresql_and_key_management.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/tests/test_postgresql_and_key_management.py) — Added 8 tests (7 executed on SQLite, 1 PostgreSQL test cleanly skipped when `TEST_POSTGRES_URL` is unset).

---

## 2. Honest Status Distinction
- **Implemented & Tested Locally (SQLite):** PostgreSQL pooling config, Alembic `upgrade head` / `downgrade base` / `upgrade head`, `LocalDevKeyProvider` key rotation & historical verification, `GET /api/v1/audit/keys` secrecy, and isolated backup/restore preserving records, checkpoints, users, and Witness receipts without private keys.
- **Not Executed (Environment Unavailable):** Live PostgreSQL 16 tests (`psql` and `docker` are not installed on this machine; `test_postgresql_live_migration_and_write` skipped cleanly).
- **Not Performed:** Actual external KMS/HSM integration (AWS KMS / Azure Key Vault / GCP KMS / Government HSM) and independent third-party security audit.

---

## 3. External KMS/HSM Integration Specification (For Future Pilot)
- **Signing API:** `sign_digest(digest_hex, key_id)` delegates Ed25519 signing to the provider without exporting private key material.
- **Provisioning & Rotation:** Keys are provisioned inside KMS/HSM; rotation marks the prior key `RETIRED` (never usable for new signatures) while retaining its public key in `list_public_keys()` for historical verification.
- **Outage & Recovery:** Signing fails closed on KMS outage; database backups (`pg_dump`) exclude private keys and rely on KMS/HSM backup/recovery policies.
