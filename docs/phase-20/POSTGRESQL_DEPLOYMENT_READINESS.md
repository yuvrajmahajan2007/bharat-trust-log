# PostgreSQL 16 Deployment Readiness — Bharat Trust Log

**Date:** 2026-12-18  
**Status:** Prepared & Migration-Tested on SQLite; Live PostgreSQL 16 Validation **OPEN** (`docker` and `psql` not installed on workstation)

## 1. Existing Infrastructure & Missing Dependencies
- **Implemented:** `build_engine_kwargs()` in `app/core/database.py` (connection pooling `pool_pre_ping=True`, `pool_size`, `max_overflow`), Alembic migrations (`0001_initial`, `0002_rfc9162_authority_root`), `WitnessUsedNonce` primary-key uniqueness, and `deploy/docker-compose.authority.yml` / `deploy/docker-compose.witness.yml` (`postgres:16-alpine`).
- **Missing on Current Host:** `docker`, `psql`, `pg_isready`, and `pg_dump` are not installed. Therefore, live PostgreSQL 16 execution was **not** performed (`test_postgresql_live_migration_and_write` skipped).

## 2. Exact Installation & Isolated Validation Procedure
1. Install Docker Engine + Docker Compose v2 (or PostgreSQL 16 server + client tools).
2. Start separate isolated PostgreSQL 16 databases for Authority (`5432`) and Witness (`5433`)—never touching `bharat_trust_log.db` or `witness/witness.db`.
3. Run `ALEMBIC_DATABASE_URL="postgresql+psycopg2://..." alembic upgrade head` against the Authority PostgreSQL DB.
4. Set `TEST_POSTGRES_URL="postgresql+psycopg2://..."` and execute `pytest -v` (verifying `test_postgresql_live_migration_and_write`, concurrent nonce `IntegrityError`, and checkpoint transactions).
5. Validate `pg_dump -Fc` backup and `pg_restore` into a clean test DB, confirming record/checkpoint/receipt integrity without private keys in DB backups.
