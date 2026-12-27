# 15-Minute Technical Demonstration Script

**Base Runbook:** `docs/phase-25/DEPARTMENT_DEMO_RUNBOOK.md`  
**Total Time:** 15 Minutes (Supervised Local Synthetic-Data Environment)

| Time | Route / Step | Action & Talking Points |
| --- | --- | --- |
| **0:00 – 2:00** | `/` (Home) | State prototype disclaimer clearly; switch English/Hindi toggle; explain SHA-256 + Ed25519 + Witness at a high level. |
| **2:00 – 5:00** | `/login` & `/department` | Log in as `ISSUING_OFFICER` (`SEC-01` RBAC); issue a synthetic land-record extract (`SYN-901/2`) and generate its QR code. |
| **5:00 – 8:00** | `/verify` | Verify the new extract via QR / record number; highlight the **factual-truth disclaimer**. |
| **8:00 – 10:30** | `/department` -> `/verify` | Issue a linked `AMENDED` version (`v2`); re-verify `v1` to show the **superseded-version notice** pointing to `v2`. |
| **10:30 – 13:00** | `/history` & `/auditor` | Inspect append-only audit trail, Witness `ONLINE` status, signed Witness receipt, RFC 9162 consistency, and queue state (`0` pending). |
| **13:00 – 15:00** | Isolated Test Evidence & Q&A | Reference `test_phase25_synthetic_pilot_simulation.py` for isolated tampering (`HASH_TAMPERING_DETECTED`) and backup/restore; review open `SEC-01`–`SEC-06` blockers. |
