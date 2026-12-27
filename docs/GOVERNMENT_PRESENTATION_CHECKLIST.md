# Government Demonstration Presentation Checklist

Use this checklist before presenting the **Bharat Trust Log** prototype to department officials.

## Pre-Demo Environment Checks
- [ ] Confirm Authority API is running on `http://127.0.0.1:8000` (`GET /api/v1/health` → `healthy / connected`).
- [ ] Confirm Witness Service is running on `http://127.0.0.1:8001` (`witness_health = ONLINE`).
- [ ] Confirm Frontend UI is running on `http://localhost:3000` (all 6 routes return HTTP `200`).
- [ ] Open `http://localhost:3000/auditor` and verify **System Health & Reliability** shows `AUTHORITY ONLINE`, `CONNECTED`, `ONLINE`, and `RECEIPT VERIFIED`.
- [ ] Ensure only synthetic demonstration records are present (use **Reset Demo Dataset** on `/auditor` if needed).

## Key Messages to State Clearly
- [ ] State upfront that this is a **prototype and proof-of-concept** with **synthetic data only**—not an officially approved, certified, or integrated government system.
- [ ] Explain that cryptographic verification proves **data integrity and origin**, **not** the factual truth of underlying claims.
- [ ] Point out the bilingual **EN | हिन्दी** toggle in the header while noting that cryptographic identifiers (`SHA-256`, `Ed25519`, `Merkle Root`) remain untranslated.
- [ ] Show **linked versioning** (`ISSUED` → `AMENDED`) rather than silent overwriting.
- [ ] Demonstrate **Witness independence** (separate DB, separate Ed25519 keypair, signed acceptance receipt, and offline retry queue recovery).
