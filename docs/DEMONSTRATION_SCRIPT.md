# Demonstration Script (Step-by-Step)

> **Prototype Notice:** All records shown during this demonstration are synthetic.

## Prerequisites
1. Authority API running on `http://127.0.0.1:8000`
2. Independent Witness running on `http://127.0.0.1:8001`
3. Next.js Frontend running on `http://localhost:3000`

## Live Walkthrough

1. **Home (`/`) & Language Toggle:**
   - Open `http://localhost:3000`. Toggle `EN | हिन्दी` in the navigation bar to demonstrate bilingual UI support while preserving cryptographic identifiers.
2. **Issue a Synthetic Certificate (`/department`):**
   - Fill out the Department Dashboard form (e.g., *Synthetic Domicile Certificate*) and submit.
   - Note the generated `BTL-2026-...` record number, SHA-256 hash, Ed25519 signature, Merkle root, and QR code.
3. **Citizen Verification & QR URL (`/verify`):**
   - Click **Open Verification Page** (or scan the QR URL `?record=...&hash=...`).
   - Show green verification badges for Ed25519 Signature, Merkle Inclusion Proof, and Hash Chain Link, plus the Scope of Verification notice.
4. **Linked Amendment (`/department` → `/verify`):**
   - On `/department`, select `AMENDED (Linked Correction)`, enter the original `BTL-2026-...` as Parent Record #, and submit.
   - Re-verify the original record on `/verify` to show the **Version Notice** linking to the newer `AMENDED` record.
5. **Record History (`/history`):**
   - Filter by category (`Certificate`, `Land Record`, `Licence`, `RTI Reply`) and inspect version badges and QR modals.
6. **Auditor Dashboard & Witness Sync (`/auditor`):**
   - Show Authority & Witness key fingerprints, System Health indicators, and click **Issue & Witness Checkpoint** to observe `RECEIPT VERIFIED`.
7. **Witness Offline & Recovery Resilience:**
   - Stop the Witness process (`port 8001`), refresh `/auditor` to see `UNREACHABLE`, click **Issue & Witness Checkpoint** to see the checkpoint queued as `RETRYING`.
   - Restart the Witness process and click **Retry Pending Queue** (or wait for the background worker) to observe automatic ordered delivery and `WITNESSED` status.
