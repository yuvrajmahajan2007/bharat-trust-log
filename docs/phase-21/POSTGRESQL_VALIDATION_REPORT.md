# PostgreSQL 16 Validation Report — Phase 21

**Date:** 2026-12-18  
**Validation Status:** **OPEN / NOT EXECUTED** (No PostgreSQL 16 instance or Docker daemon available on host)

## 1. What Was Tested Locally (SQLite Only)
- `test_database_pooling_config_for_sqlite_and_postgres` (`PASSED`): Verified `build_engine_kwargs()` produces PostgreSQL pooling kwargs (`pool_pre_ping=True`, `pool_size`, `max_overflow`) without SQLite-only `check_same_thread`.
- `test_alembic_upgrade_and_downgrade_isolated` & `test_alembic_0002_rfc9162_authority_migration_isolated` (`PASSED`): Verified Alembic `0001_initial` and `0002_rfc9162_authority_root` on isolated SQLite DBs.
- `test_postgresql_live_migration_and_write` (**`SKIPPED`**): Skipped because `TEST_POSTGRES_URL` is unset and no PostgreSQL server is running locally.

## 2. What Remains Unverified Until PostgreSQL 16 Is Provisioned
- Live Alembic `upgrade head` against PostgreSQL 16.
- Concurrent `WitnessUsedNonce` primary-key `IntegrityError` under PostgreSQL MVCC.
- Multi-writer checkpoint transactions, rollback behavior, and `pg_dump` / `pg_restore` backup/restore.

*Note: Existing live 9-record SQLite demo (`bharat_trust_log.db`) and `witness/witness.db` were not touched.*
