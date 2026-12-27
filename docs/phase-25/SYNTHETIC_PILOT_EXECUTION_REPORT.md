# Synthetic Pilot Execution Report — Phase 25

**Date:** 2026-12-18  
**Use Case:** Maharashtra Revenue & Land Records (Proposed, Synthetic Data Only) — *Land Record Extract Verification & Amendment History*  
**Disclaimer:** Local supervised simulation only. Not an official government pilot, departmental sandbox, or production deployment.

## Observed Execution Summary (`test_phase25_supervised_synthetic_land_records_pilot_simulation`)
1. **Role & Tenant Enforcement:** `AUDITOR` (`403`) and cross-tenant `Transport (Synthetic)` officer (`403`) were blocked from issuing records under `Maharashtra Revenue & Land Records (Synthetic)`.
2. **Synthetic Issuance (`v1`):** `ISSUING_OFFICER` issued synthetic land-record extract (`201 Created`, `SYN-901/2`, `synthetic: true`), followed by checkpoint 1 sync (`witness_accepted=True`).
3. **Linked Amendment (`v2`):** Officer issued linked amendment (`version=2`, `record_action="AMENDED"`, `parent_record_number=v1`).
4. **Citizen Verification:** `POST /api/v1/verify` on `v1` returned `verified=True`, `superseded_by=v2`, `latest_version_action="AMENDED"`, and `integrity_disclaimer` stating cryptographic verification does not prove factual truth; `v2` returned `verified=True`, `superseded_by=None`.
5. **Witness & RFC 9162:** Checkpoint 2 sync returned `witness_accepted=True`, verified Ed25519 Witness receipt, and `GET /api/v1/audit/consistency?first_size=1&second_size=2` returned `verified=True` (`RFC_9162_SHA256`).
6. **Isolated Tampering:** Mutating `v1.summary` directly in the isolated test DB caused `/api/v1/audit/summary` to report `integrity_status="COMPROMISED"` with `HASH_TAMPERING_DETECTED`.
