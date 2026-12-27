# Live Server Restart & Smoke Test Report

**Date:** 2026-12-18  
**Workspace:** `C:\Users\yuvra\.gemini\antigravity\scratch\bharat-trust-log`

## 1. Old & New Task / Process Status
| Service | Previous Task | New Task | URL | Status |
| --- | --- | --- | --- | --- |
| **Authority API** (`uvicorn app.main:app --host 127.0.0.1 --port 8000`) | `task-906` (Cancelled cleanly) | `task-1592` (Running daemon) | `http://127.0.0.1:8000` | **HTTP 200** |
| **Witness Service** (`uvicorn witness.app:app --host 127.0.0.1 --port 8001`) | `task-724` (Kept running) | `task-724` (Running daemon) | `http://127.0.0.1:8001` | **HTTP 200** |
| **Next.js Frontend** (`npm run start -- -p 3000`) | `task-838` (Cancelled cleanly) | `task-1593` (Running daemon) | `http://localhost:3000` | **HTTP 200** |

## 2. Live Smoke Test Results (Actual HTTP & WebCrypto Responses)
| # | Feature Tested | Observed Result | Status |
| --- | --- | --- | --- |
| 1 | Authority `/api/v1/health`, Witness `/health`, Frontend routes (`/`, `/verify`, `/auditor`, `/department`, `/history`, `/about`, `/login`) | All returned **HTTP 200** | **PASS** |
| 2 | Public `GET /api/v1/records` redaction | Returned `9` records; `recipient_name` is `null` on all 9 (`recipient_redacted=true` on the 7 records that have recipients) | **PASS** |
| 3 | Authorized department access (`officer.revenue` -> `/records/department/protected/BTL-2026-000001` vs cross-tenant `BTL-2026-000005`) | Same-tenant `200` with unredacted `recipient_name`; cross-tenant `403 Forbidden`; logged out cleanly | **PASS** |
| 4 | Online verification (`POST /api/v1/verify` on `BTL-2026-000001`) | `200`, `verified=true`, `recipient_name=null` | **PASS** |
| 5 | Proof-bundle JSON download (`GET /api/v1/records/BTL-2026-000001/proof-bundle?download=true`) | `200`, `Content-Disposition: attachment; filename="BTL-2026-000001.btl-proof.json"` | **PASS** |
| 6 | Offline WebCrypto verification of live exported bundle | `verifyProofBundleOffline` returned **`VALID`** against live Authority & Witness trust anchors | **PASS** |
| 7 | Tampered proof rejection on live bundle | Modifying `canonical_payload.summary` returned **`INVALID`** | **PASS** |
| 8 | RFC 9162 Consistency Inspector (`GET /api/v1/checkpoints` + `GET /api/v1/audit/consistency?first_size=1&second_size=9`) | `9` checkpoints listed; `1 -> 9` returned **`VALID`** | **PASS** |
| 9 | Tampered consistency proof rejection (`POST /api/v1/audit/consistency/verify`) | Flipping 1 hex character returned **`INVALID`** | **PASS** |
| 10 | Printable Verified Certificate QR (`GET /api/v1/records/BTL-2026-000001/qr?format=json`) | `verification_url` points to `http://localhost:3000/verify?record=BTL-2026-000001&hash=...` with PNG `qr_data_uri` | **PASS** |
| 11 | Witness status & checkpoint verification | `ONLINE`, `witness_receipt_verified=true` | **PASS** |

## 3. Final Database Preservation & Health Summary (`GET http://127.0.0.1:8000/api/v1/audit/summary`)
- **Database Path:** `C:\Users\yuvra\.gemini\antigravity\scratch\bharat-trust-log\backend\bharat_trust_log.db`
- **`total_records`:** `9`
- **`integrity_status`:** `"HEALTHY"`
- **`witness_health`:** `"ONLINE"`
- **`witness_receipt_verified`:** `true`
- **`pending_queue_count`:** `0`
- **`failed_queue_count`:** `0`
- **Failed / Blocked Tests:** None.
