# Presentation Readiness Checklist

Use this checklist before any live demonstration to government officials.

## 1. Service Startup Checks
- [ ] Authority API running on `http://127.0.0.1:8000` (`GET /api/v1/health` returns `healthy` / `connected`).
- [ ] Independent Witness running on `http://127.0.0.1:8001` (`GET /health` returns `healthy`).
- [ ] Next.js Frontend running on `http://localhost:3000` (all 6 routes return HTTP `200`).

## 2. Browser Checks
- [ ] Prototype disclaimer banner is visible at the top of the page.
- [ ] `EN | हिन्दी` toggle switches UI labels cleanly without translating `SHA-256`, `Ed25519`, or `Merkle Tree`.
- [ ] `/auditor` **System Health & Reliability** shows `AUTHORITY ONLINE`, `CONNECTED`, `ONLINE`, and `RECEIPT VERIFIED`.

## 3. Synthetic Data & Backup Checks
- [ ] Confirm only synthetic demonstration records are in the database (no real citizen PII).
- [ ] Verify `backend/backups/` and `backend/witness/backups/` are writable for coordinated demo reset backups.
- [ ] If resetting demo data, confirm both local Authority and Witness are running so a new demo trust epoch is initialized cleanly (see `docs/DEMO_RESET_AND_RECOVERY.md`).

## 4. Security Disclosures (Must State Verbally & On-Screen)
- [ ] State clearly: prototype only, not officially approved, certified, or production-ready.
- [ ] State clearly: cryptographic verification proves integrity and origin, **not** factual truth.
- [ ] State clearly: local Witness runs on the same host in this demo (not geographically independent).
- [ ] State clearly: officer authentication is not yet implemented on `/department`.

## 5. Offline Recovery Rehearsal
- [ ] Rehearse stopping Witness (`port 8001`), observing `UNREACHABLE` + `RETRYING` queue item, restarting Witness, and observing `WITNESSED` + `RECEIPT VERIFIED`.
