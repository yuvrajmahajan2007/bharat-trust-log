# Department Demo Runbook — Maharashtra Revenue & Land Records (Synthetic)

**Date:** 2026-12-18

1. **Pre-Check:** Confirm `http://127.0.0.1:8000/api/v1/health`, `http://127.0.0.1:8001/health`, and `http://localhost:3000` are running and `audit/summary` shows `HEALTHY` / `ONLINE`.
2. **Walkthrough:** Show `/login` (RBAC), `/department` (synthetic land-record extract issuance & amendment), `/verify` (QR + superseded-version notice + factual-truth disclaimer), `/history`, and `/auditor` (Witness receipt, RFC 9162 consistency, and queue status).
3. **Safety Rule:** Never run destructive tampering or reset against the live demo DB; use `pytest tests/test_phase25_synthetic_pilot_simulation.py` for isolated tampering/backup rehearsals.
