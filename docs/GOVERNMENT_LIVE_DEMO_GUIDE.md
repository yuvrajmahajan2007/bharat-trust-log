# Government Live Demonstration Guide

> **Prototype Notice:** All records in this demonstration are synthetic. Cryptographic verification proves **data integrity and origin**, **not** the factual truth of underlying document claims.

---

## 1. Pre-Demo Checklist
- Confirm `backend/.venv` and `frontend/node_modules` are installed.
- Confirm `backend/bharat_trust_log.db` and `backend/witness/witness.db` exist and contain synthetic data only.
- Review `docs/PRESENTATION_READINESS_CHECKLIST.md`.

## 2. Starting All Three Local Services
Open three terminals in `C:\Users\yuvra\.gemini\antigravity\scratch\bharat-trust-log`:

1. **Authority Backend (Port `8000`):**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Independent Witness Service (Port `8001`):**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn witness.app:app --host 127.0.0.1 --port 8001
   ```
3. **Next.js Frontend (Port `3000`):**
   ```powershell
   cd frontend
   npm run start -- -p 3000
   ```

## 3. Browser URLs
- **Home:** `http://localhost:3000`
- **Department Dashboard:** `http://localhost:3000/department`
- **Citizen Verification:** `http://localhost:3000/verify`
- **Auditor Dashboard:** `http://localhost:3000/auditor`
- **Record History:** `http://localhost:3000/history`
- **About:** `http://localhost:3000/about`

## 4. Exact Demonstration Sequence & Expected Outcomes
1. **Home & Language Toggle (`/`):** Show the top prototype disclaimer banner; toggle `EN | हिन्दी` to show bilingual UI while `BHARAT TRUST LOG` and `SHA-256` remain untranslated.
2. **Issue Synthetic Certificate (`/department`):** Submit a synthetic certificate. Expected: `BTL-2026-...` record number, SHA-256, Merkle Root, Ed25519 signature, and PNG QR code.
3. **Citizen & QR Verification (`/verify`):** Click **Open Verification Page →**. Expected: `Document Verified` (`CRYPTOGRAPHICALLY VALID`), green checks for Signature & Hash, Merkle Inclusion Proof, Hash Chain Link, and the Scope of Verification disclaimer.
4. **Linked Amendment (`/department` → `/verify`):** Issue an `AMENDED` record referencing the original `BTL-2026-...`. Re-verify the original record to show the amber **Version Notice** linking to the newer record.
5. **History & Auditor (`/history`, `/auditor`):** Show reverse-chronological version chain on `/history`. On `/auditor`, show **System Health & Reliability** (`AUTHORITY ONLINE`, `CONNECTED`, `ONLINE`, `RECEIPT VERIFIED`) and key fingerprints.
6. **Checkpoint Sync:** Click **Issue & Witness Checkpoint** on `/auditor`. Expected: new checkpoint accepted (`WITNESSED`) and `RECEIPT VERIFIED`.
7. **Witness Offline & Recovery:**
   - Stop the Witness terminal (`Ctrl+C` on port `8001`).
   - Refresh `/auditor` → Witness Connectivity shows `UNREACHABLE`.
   - Click **Issue & Witness Checkpoint** → queued as `RETRYING` (`Pending / Failed Queue: 1`), never falsely marked `WITNESSED`.
   - Restart the Witness terminal (`port 8001`) and click **Retry Pending Queue** (or wait ~5s for the background worker) → status transitions to `WITNESSED` and `RECEIPT VERIFIED`.

## 5. Backup & Reset Precautions
- **Never** manually delete `bharat_trust_log.db` or `witness.db` during a demo.
- To restore baseline synthetic records between demos, ensure **both** Authority (`8000`) and local Witness (`8001`) are running, then click **Reset Demo Dataset** on `/auditor`.
- This creates JSON backups in `backend/backups/` and `backend/witness/backups/`, preserves all prior Witness checkpoints under the previous `log_id`, and initializes a new local demo trust epoch (`bharat-trust-log-demo-<timestamp>`). See `docs/DEMO_RESET_AND_RECOVERY.md` for details.
