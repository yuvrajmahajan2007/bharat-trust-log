# Sprint 2 — Privacy Test Results

**Date:** 2026-12-18  
**Test File:** [test_sprint2_privacy_redaction.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/tests/test_sprint2_privacy_redaction.py)

| Check | Outcome |
| --- | --- |
| Public `GET /api/v1/records` redacts `recipient_name` & nested sensitive metadata | **PASS** |
| Public `GET /api/v1/records/{id}` redacts `recipient_name` | **PASS** |
| Public `POST /api/v1/verify` remains valid (`verified=True`) with redacted record | **PASS** |
| Authorized same-department officer accesses unredacted `/records/department/protected/{id}` | **PASS** |
| Unauthenticated (`401`), Auditor (`403`), and cross-tenant (`403`) requests blocked without leaking PII | **PASS** |
| Proof bundle exports `privacy_notice` & zero secrets | **PASS** |
| Sprint 1 WebCrypto offline verifier (`node --experimental-strip-types tests/offlineVerifier.test.mjs`) | **9/9 PASS** |
