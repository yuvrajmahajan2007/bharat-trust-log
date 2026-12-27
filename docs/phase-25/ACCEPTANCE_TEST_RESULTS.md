# Phase 25 — Acceptance Test Results

**Date:** 2026-12-18  
**Test File:** [test_phase25_synthetic_pilot_simulation.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/tests/test_phase25_synthetic_pilot_simulation.py)

| Scenario | Expected Outcome | Observed Outcome | Status |
| --- | --- | --- | --- |
| Role & cross-tenant issuance denial | `403 Forbidden` | `403` for `AUDITOR` & `Transport` officer | **PASS** |
| Synthetic extract issuance (`v1`) | `201 Created` + Witness checkpoint 1 | `201`, `witness_accepted=True` | **PASS** |
| Linked amendment (`v2`) | `version=2`, `parent_record_number=v1` | `201`, `version=2`, linked to `v1` | **PASS** |
| Citizen verification (`v1` superseded, `v2` current) | `superseded_by=v2` on `v1`, `None` on `v2` | Exact match + factual disclaimer | **PASS** |
| Witness receipt & RFC 9162 consistency (`1->2`) | Valid Ed25519 receipt + `verified=True` | Receipt verified + `RFC_9162_SHA256` `verified=True` | **PASS** |
| Isolated backup & restore | 2 checkpoints + 2 `WitnessCheckpointRfc9162` rows | Restored cleanly in isolated dir | **PASS** |
| Isolated tampering detection | `COMPROMISED` + `HASH_TAMPERING_DETECTED` | `COMPROMISED` + `HASH_TAMPERING_DETECTED` | **PASS** |
| Live PostgreSQL 16 (`test_postgresql_live_migration_and_write`) | Run against PG 16 | **SKIPPED** (PG 16 unavailable locally) | **SKIPPED** |
