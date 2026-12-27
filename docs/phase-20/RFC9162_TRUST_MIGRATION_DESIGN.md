# RFC 9162 Trust Migration Design

**Date:** 2026-12-18  
**Status:** Backward-Compatible Schema & Pinning Implemented; Tested on Isolated DBs (Live Demo DB Untouched)

## 1. Problem Addressed (Phase 19 Finding)
Previously, `WitnessedCheckpoint` did not persist `rfc9162_root`, so compact RFC 9162 consistency verification (when `leaf_hashes` is omitted) could not cross-check `prior_rfc9162_root` against a Witness-persisted root.

## 2. Backward-Compatible Schema Design
- **Witness Extension Table (`WitnessCheckpointRfc9162` / `witness_checkpoint_rfc9162`):** Persists `(checkpoint_hash PK, log_id, checkpoint_seq, tree_size, rfc9162_root, created_at)` without altering existing `witnessed_checkpoints` rows.
- **Pinning & Conflict Detection (`witness/service.py`):**
  - Rejects conflicting `rfc9162_root` for any already-persisted `(log_id, tree_size)` (`409 CONFLICTING_RFC9162_ROOT`).
  - Pins compact `consistency_proof` submissions against the persisted `WitnessCheckpointRfc9162.rfc9162_root` (`409 INCONSISTENT_PRIOR_RFC9162_ROOT` if forged).
- **Authority Migration (`alembic/versions/0002_rfc9162_authority_root.py`):** Adds nullable `rfc9162_root` to `signed_checkpoints` on upgrade and drops it cleanly on downgrade.

## 3. Legacy Preservation & Trust-Epoch Cutover
- Existing live demo `bharat_trust_log.db` and `witness/witness.db` are **not** migrated or altered.
- Legacy padded `compute_merkle_root` remains preserved for historical signatures; retiring legacy padded roots as the primary checkpoint field requires starting a new `log_id` trust epoch.
