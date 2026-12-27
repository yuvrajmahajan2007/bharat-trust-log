# Backup & Restore Evidence — Phase 25

**Date:** 2026-12-18  
**Scope:** Isolated temporary SQLite pair (`tmp_path`) — Live 9-record demo DB untouched.

- **Procedure Executed:** Disposed SQLAlchemy engines on clean isolated `p25_authority.db` and `p25_witness.db` (after 2 records, 2 checkpoints, and 2 `WitnessCheckpointRfc9162` entries), copied both files to `tmp_path/backup/`, restored to `tmp_path/restored_*.db`, and verified `WitnessedCheckpoint.count() == 2` and `WitnessCheckpointRfc9162.count() == 2` prior to running the destructive tampering step.
- **Limitation:** PostgreSQL `pg_dump` / `pg_restore` backup/restore remains unverified locally (`psql`/`pg_dump` not installed).
