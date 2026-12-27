# PostgreSQL Security Test Report — Phase 22

**Date:** 2026-12-18  
**Live PostgreSQL 16 Status:** **NOT EXECUTED / OPEN** (`docker` and `psql` unavailable on workstation)

## 1. Local SQLite Regression & Schema Evidence
- `test_database_pooling_config_for_sqlite_and_postgres`: `PASSED`
- `test_alembic_upgrade_and_downgrade_isolated`: `PASSED`
- `test_alembic_0002_rfc9162_authority_migration_isolated`: `PASSED`
- `test_first_use_acceptance_and_duplicate_rejection` & `test_concurrent_duplicate_requests_only_one_succeeds` (SQLite): `PASSED`
- `test_witness_persists_rfc9162_root_and_pins_prior_root`: `PASSED`
- `test_postgresql_live_migration_and_write`: **`SKIPPED`** (`TEST_POSTGRES_URL` not set)

## 2. Required External PostgreSQL 16 Validation
When an isolated PostgreSQL 16 instance is available, execute `TEST_POSTGRES_URL="postgresql+psycopg2://..." python deploy/run_reproducible_validation.py` plus `pg_dump -Fc` / `pg_restore` verification.
