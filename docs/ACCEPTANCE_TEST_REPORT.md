# Phase 6A — Acceptance Test Report

**Project:** Bharat Trust Log (Prototype Demonstration System)  
**Audit Date:** 2026-12-18  
**Verdict:** **PASS WITH LIMITATIONS** — Suitable for a **supervised government prototype demonstration** using synthetic data only. Not approved or hardened for production government deployment.

---

## 1. Automated Test Suite Results (`pytest`)

Command: `.\.venv\Scripts\python.exe -m pytest -v`  
Result: **29 passed, 0 failed** in `12.40s` (isolated temporary SQLite databases).

| Suite | Tests | Result | Scope Verified |
| --- | --- | --- | --- |
| `tests/test_api.py` | 3 | **PASS** | Health endpoint, record issuance + amendment + Merkle inclusion + QR, tampering & deletion detection |
| `tests/test_demo_reset.py` | 5 | **PASS** | Authority-only reset rollback rejection, coordinated local epoch reset + dual JSON backup + preserved Witness history, `403` block in production & remote Witness, fail-closed `503` when Witness down, retry queue recovery |
| `tests/test_remote_witness_security.py` | 5 | **PASS** | Independent Authority/Witness Ed25519 keypairs, HMAC + timestamp + nonce replay protection, invalid witness receipt rejection, untrusted authority key rejection, HTTPS enforcement in production |
| `tests/test_retry_queue.py` | 6 | **PASS** | Offline queuing (`RETRYING`), automatic recovery delivery (`WITNESSED`), idempotency, pre-delivery signature check, strict `checkpoint_seq` ordering, persistence across restarts |
| `tests/test_tampering_detection.py` | 5 | **PASS** | Clean DB `HEALTHY`, `HASH_TAMPERING_DETECTED`, `SEQUENCE_GAP_OR_REORDER`, `CHAIN_LINK_MISMATCH`, `INVALID_ED25519_SIGNATURE` |
| `tests/test_witness_and_checkpoints.py` | 6 | **PASS** | Normal checkpoint acceptance, invalid signature rejection, lower `tree_size` rejection, conflicting root rejection, tail-truncation rollback detection, witness DB persistence |
| `tests/test_witness_resilience.py` | 2 | **PASS** | Witness unreachable reporting, failed sync logging, recovery on restart |

---

## 2. Live Browser & API Walkthrough Results

Executed against live servers (`http://localhost:3000`, `http://127.0.0.1:8000`, `http://127.0.0.1:8001`):

| Area | Observed Result | Verdict |
| --- | --- | --- |
| Prototype Disclaimer & Bilingual UI (`EN \| हिन्दी`) | Top prototype banner visible; `हिन्दी` translated UI labels while preserving `BHARAT TRUST LOG`, `SHA-256`, `Ed25519`, `Merkle Tree`; `EN` restored English. | **PASS** |
| All 6 Routes (`/`, `/department`, `/verify`, `/auditor`, `/history`, `/about`) | All 6 routes loaded cleanly in browser and returned HTTP `200` with zero runtime errors. | **PASS** |
| Synthetic Certificate Issuance & QR (`/department`) | Issued `BTL-2026-000008`; displayed SHA-256, Merkle Root, Ed25519 signature, and 160x160 PNG QR code. | **PASS** |
| Citizen Verification (`/verify?record=BTL-2026-000008`) | Displayed `Document Verified` (`CRYPTOGRAPHICALLY VALID`), green checks for Signature & Hash, Merkle Inclusion Proof, Hash Chain Link, and Scope of Verification disclaimer. | **PASS** |
| Linked Amendment & Superseded Notice | Issued `BTL-2026-000009` (`AMENDED`, parent `BTL-2026-000008`); re-verifying `BTL-2026-000008` displayed amber `Version Notice` linking to `BTL-2026-000009`. | **PASS** |
| Record History (`/history`) | Displayed all records in reverse chronological order with `v1`/`v2` and `Parent:` links. | **PASS** |
| Auditor Dashboard & System Health (`/auditor`) | Displayed `AUTHORITY ONLINE`, `Database Connectivity: CONNECTED`, `Witness Connectivity: ONLINE`, `Receipt Verification: VERIFIED`, Authority & Witness key fingerprints, and `Pending / Failed Queue: 0 (0 failed)`. | **PASS WITH LIMITATIONS** *(local single-host witness)* |

---

## 3. Defects Found & Fixed During Audit

1. **Gitignore Hygiene Gap (Fixed):** `witness/.dev_witness_ed25519_key.json` and `backups/` were missing from `.gitignore`. Added `.dev_witness_ed25519_key.json`, `witness/.dev_witness_ed25519_key.json`, and `backups/` to `.gitignore`.
2. **Production Demo Reset Test Coverage (Fixed):** Added `test_demo_reset_blocked_in_production` in `backend/tests/test_demo_reset.py` to verify `POST /api/v1/demo/reset` returns HTTP `403` when `APP_ENV=production`.

---

## 4. Major Area Verdicts

| Area | Verdict | Notes |
| --- | --- | --- |
| Cryptographic Integrity & Tampering Detection | **PASS** | SHA-256, Ed25519, hash chains, and Merkle proofs verified by tests and live UI. |
| Independent Witness & Retry Queue | **PASS WITH LIMITATIONS** | Separate DB, separate Ed25519 key, HMAC auth, signed receipts, and ordered retry work; local demo runs on same host. |
| Security & Access Control | **PASS WITH LIMITATIONS** | No officer authentication on `/department` issuance; prototype only. |
| Documentation Accuracy | **PASS** | All 7 docs match actual implementation, disclose limitations, and avoid unsupported compliance/endorsement claims. |
