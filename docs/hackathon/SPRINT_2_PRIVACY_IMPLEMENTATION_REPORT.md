# Hackathon Sprint 2 — Privacy Implementation Report

**Date:** 2026-12-18  
**Project:** Bharat Trust Log (INCURSION 2027)

## 1. Sensitive Fields Identified in Public APIs
Before Sprint 2, `GET /api/v1/records`, `GET /api/v1/records/{id}`, and `POST /api/v1/verify` returned `RecordResponse` directly, exposing:
- `recipient_name` (e.g., `"Aarav Sharma (Synthetic Demo)"`)
- Unfiltered `metadata` keys (e.g., `roll_no`, or potential `aadhaar`, `pan`, `phone`, `email`, `address`, `dob`, `bank_account`, `passport`).

## 2. Files Changed
- [record.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/schemas/record.py) — Added `PublicRecordResponse` (`recipient_name=None`, `recipient_redacted: bool`), updated `VerifyResponse.record`, and added `ProofBundleResponse.privacy_notice`.
- [records.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/records.py) — Added `_redact_metadata()` (recursive) + `_to_public_response()`, updated `GET /records` and `GET /records/{id}` to return `PublicRecordResponse`, and added `GET /records/department/protected/{id}` (scoped to `ROLE_ISSUING_OFFICER`/`ROLE_DEPARTMENT_ADMIN` + same `department`).
- [verify.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/verify.py) — Switched `VerifyResponse.record` to `_to_public_response(record)`.
- [api.ts](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/frontend/src/lib/api.ts) & [verify/page.tsx](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/frontend/src/app/verify/page.tsx) — Updated UI to display `"Redacted in public view (Authorized department access only)"` when `recipient_redacted` is true.

## 3. Before vs. After Example (Synthetic Data)
- **Before (`GET /api/v1/records/BTL-2026-000001`):** `"recipient_name": "Aarav Sharma (Synthetic Demo)"`
- **After (`GET /api/v1/records/BTL-2026-000001`):** `"recipient_name": null, "recipient_redacted": true` (while `document_hash`, `signature_hex`, `merkle_root_at_issue`, and verification status remain intact).

## 4. Proof-Bundle Privacy & Limitations
- Existing signed records commit `recipient_name` inside `document_hash = SHA-256(canonical_record_payload(...))`. Omitting it from `canonical_payload` would break offline WebCrypto verification of existing records. Therefore `ProofBundleResponse` preserves `canonical_payload` for backward compatibility, adds an explicit `privacy_notice` stating SHA-256 commitment is **not** anonymization, and new records should omit unnecessary personal data from committed fields.
