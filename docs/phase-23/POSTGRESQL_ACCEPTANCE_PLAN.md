# PostgreSQL 16 Acceptance Test Plan

**Date:** 2026-12-18  
**Status:** Ready to Execute Once PostgreSQL 16 Is Provisioned (Currently **UNVERIFIED** Locally)

1. **Provision Isolated Databases:** Start two clean PostgreSQL 16 databases (`btl_test_authority`, `btl_test_witness`) via `deploy/docker-compose.isolated-validation.yml` or dedicated PG 16 server. Never target the 9-record SQLite demo.
2. **Alembic Migration Check:** Set `ALEMBIC_DATABASE_URL` to `btl_test_authority`, run `alembic upgrade head` (`0001_initial` -> `0002_rfc9162_authority_root`), verify `alembic downgrade 0001_initial`, and re-upgrade to `head`.
3. **Automated Suite Execution:** Set `TEST_POSTGRES_URL` and run `python deploy/run_reproducible_validation.py` — confirm `test_postgresql_live_migration_and_write` **PASSES** (0 skipped).
4. **Concurrency & RFC 9162 Check:** Verify concurrent `WitnessUsedNonce` inserts (exactly 1 succeeds, duplicates fail `401`) and `WitnessCheckpointRfc9162` root pinning under PostgreSQL MVCC.
5. **Backup & Restore:** Run `pg_dump -Fc` -> `pg_restore` into a third clean DB and verify record count, checkpoint receipts, and zero private keys in backup.
