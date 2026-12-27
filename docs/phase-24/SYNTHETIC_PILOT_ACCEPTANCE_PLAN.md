# Synthetic Pilot Acceptance Plan — Phase 24

**Date:** 2026-12-18  
**Data Policy:** 100% Synthetic Records Only (e.g., `SYN-LAND-2026-001`, `Taluka Sample-A`)

## End-to-End Synthetic Pilot Scenario & Acceptance Criteria
1. **Original Synthetic Land-Record Extract:** `ISSUING_OFFICER` issues a synthetic extract (`version=1`, `record_action="ISSUED"`). *Pass:* Anchored with SHA-256 + Ed25519 signature + QR verification URL.
2. **Subsequent Amendment:** Officer issues a linked amendment (`record_action="AMENDED"`, `parent_record_number`, `version=2`). *Pass:* Verifying `v1` displays a clear **superseded-version notice** pointing to `v2`.
3. **Citizen-Friendly Verification:** Citizen scans QR / enters record number on `/verify`. *Pass:* Displays plain-language integrity result + explicit statement that cryptographic verification does not prove legal ownership.
4. **Tampering Detection (Isolated Test Only):** Direct field mutation in an isolated test DB triggers `HIGH` `HASH_TAMPERING_DETECTED` and `COMPROMISED` status.
5. **Witness Checkpoint & RFC 9162 Consistency:** `AUDITOR` syncs checkpoints; Witness verifies Ed25519 signature, persists `WitnessCheckpointRfc9162`, verifies `SUBPROOF` (`RFC9162_CONSISTENCY_VERIFIED` / `PREFIX_AND_RFC9162_VERIFIED`), and returns signed Witness receipt.
