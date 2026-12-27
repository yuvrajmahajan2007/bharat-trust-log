# Presentation Day Runbook

## 1. Pre-Session Startup (5 Minutes Before Demo)
Verify all three local services are running (already running on this workstation):
1. **Authority API (`127.0.0.1:8000`):** `http://127.0.0.1:8000/api/v1/health` → `healthy / connected`
2. **Witness Service (`127.0.0.1:8001`):** `http://127.0.0.1:8001/health` → `healthy`
3. **Frontend UI (`localhost:3000`):** `http://localhost:3000` → HTTP `200`

Open `http://localhost:3000/auditor` and confirm **System Health & Reliability** shows:
- `AUTHORITY ONLINE`
- Database Connectivity: `CONNECTED`
- Witness Connectivity: `ONLINE`
- Receipt Verification: `VERIFIED`

## 2. Live Demonstration Flow
Follow [GOVERNMENT_LIVE_DEMO_GUIDE.md](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/docs/GOVERNMENT_LIVE_DEMO_GUIDE.md):
1. Show prototype banner & `EN | हिन्दी` toggle on `/`.
2. Issue synthetic certificate on `/department` → show QR code.
3. Verify on `/verify` → show green checks & **Scope of Verification** notice.
4. Issue `AMENDED` record → re-verify original record to show amber **Version Notice**.
5. Inspect `/history` and `/auditor` (fingerprints, checkpoints, `RECEIPT VERIFIED`).
6. *(Optional)* Stop Witness (`8001`) → show `UNREACHABLE` + `RETRYING` queue → restart Witness → show `WITNESSED`.

## 3. Between-Session Reset
- Only reset between sessions via **Reset Demo Dataset** on `/auditor` while **both** Authority and Witness are running (see `docs/DEMO_RESET_AND_RECOVERY.md`).
- Backups are automatically saved to `backend/backups/` and `backend/witness/backups/`.
