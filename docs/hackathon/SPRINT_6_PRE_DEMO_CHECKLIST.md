# Sprint 6 — Pre-Demo Checklist & Health-Check Procedure

Run this **10 minutes before** the live INCURSION 2027 evaluation. Do **not** reset or mutate the database.

---

## 1. Automated Non-Destructive Health Check

```powershell
cd "C:\Users\yuvra\.gemini\antigravity\scratch\bharat-trust-log\backend"
.\.venv\Scripts\python.exe tests\pre_demo_healthcheck.py
```

**Expected Output:** `"overall_ready": true` with all 8 checks `PASS`:
1. `frontend_routes`: All 7 routes (`/`, `/verify`, `/auditor`, `/department`, `/history`, `/about`, `/login`) return HTTP `200`.
2. `authority_health`: `http://127.0.0.1:8000/api/v1/health` returns `healthy`.
3. `witness_health`: `http://127.0.0.1:8001/health` returns `healthy`.
4. `database_integrity_and_count`: `total_records == 9`, `integrity_status == "HEALTHY"`.
5. `witness_telemetry_and_queues`: `witness_health == "ONLINE"`, `witness_receipt_verified == true`, `pending_queue_count == 0`, `failed_queue_count == 0`.
6. `signed_checkpoint_validity`: Authority Ed25519 checkpoint signature verifies `True`.
7. `witness_receipt_validity`: Witness Ed25519 acceptance receipt signature verifies `True`.
8. `offline_bundle_and_privacy`: `GET /api/v1/records/BTL-2026-000001/proof-bundle` returns `200` with all required sections, and `recipient_name` is redacted on public listings.

---

## 2. Manual Browser Sanity Check (60 Seconds)
1. Open `http://localhost:3000` in a clean browser window.
2. Confirm English loads by default, toggle **हिंदी (Hindi)** and back to **English**.
3. Open `/verify`, verify `BTL-2026-000001`, and download `.btl-proof.json` to have a local backup ready for the Offline WebCrypto demo.
4. Open `/auditor` and confirm the RFC 9162 Consistency Inspector loads checkpoints cleanly.
5. Keep `docs/hackathon/SPRINT_5_PERFORMANCE_BENCHMARK_REPORT.md` and `docs/hackathon/SPRINT_6_JUDGE_QA_25_PLUS.md` open for Q&A reference.
