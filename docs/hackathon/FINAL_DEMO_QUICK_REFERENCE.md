# Bharat Trust Log — Final Demo Quick Reference (4–5 Minutes)

**Live URLs:** Frontend `http://localhost:3000` | Authority `http://127.0.0.1:8000` | Witness `http://127.0.0.1:8001`  
**Pre-Demo Check:** `cd backend; .\.venv\Scripts\python.exe tests\pre_demo_healthcheck.py` → Expect `"overall_ready": true` (`8/8` `PASS`).

---

## Live Demo Sequence (Read-Only on Preserved 13-Record Dataset)

| Time | Page / Action | Expected Outcome & Judge Takeaway |
|---|---|---|
| **0:00 – 0:45** | Open `/` → point out **Prototype Disclaimer**, **13** records, **HEALTHY** status, **ONLINE** Witness (`CP#11, tree_size=13`). Click **हिंदी (Hindi)** toggle in navbar, then switch back to **English**. | Proves live health, Independent Witness sync, and full bilingual citizen accessibility without breaking cryptographic identifiers. |
| **0:45 – 1:45** | Go to `/verify` → enter `BTL-2026-000013` (or paste its QR verification URL into QR Helper) → click **Verify Authenticity** → click **Generate Verified Certificate**. | Shows `VALID` online verification, `recipient_name` masked on public APIs (privacy-by-design), printable Verified Certificate with QR, and integrity-vs-truth disclaimer. |
| **1:45 – 2:45** | On `/verify` → download `.btl-proof.json` for `BTL-2026-000013` → use **Verify Offline (In-Browser)** with pinned trust anchors. | Browser WebCrypto verifies SHA-256, Ed25519, Merkle inclusion (`CP#11, tree_size=13`), and Witness receipt locally (`VALID`). Removing trust anchors returns `INCOMPLETE_OR_UNTRUSTED`. |
| **2:45 – 3:45** | Go to `/auditor` → inspect **Authority Checkpoint (`CP#11, tree_size=13`)** and **Witness Receipt Verified (`true`)** → run **RFC 9162 Consistency Inspector** (`size 7 -> 13`). | Shows `SUBPROOF` hash transitions proving append-only growth without history rewriting. |
| **3:45 – 4:30** | Summarize isolated security tests (`91 passed, 1 skipped` backend pytest; `30 passed, 0 failed` frontend) + local synthetic benchmarks + honest production prerequisites. | Demonstrates engineering rigor and transparency (PostgreSQL 16 live run, two-host mTLS, KMS/HSM, departmental SSO remain post-hackathon steps). |

---

## Live Failure Fallbacks
- **Authority (`8000`) unavailable:** Immediately run **Verify Offline (In-Browser)** on `/verify` using a downloaded `.btl-proof.json`—proving zero-trust client-side verification works even when the server is down.
- **Witness (`8001`) unavailable:** Show `/auditor` reporting `UNREACHABLE` + persistent retry queue (`witness_delivery_queue`) rather than faking acceptance.
- **Pre-generated Tampered Samples:** Use `docs/samples/` (`synthetic_valid.btl-proof.json` + 3 `synthetic_tampered_*.btl-proof.json` files with `synthetic_trust_anchors.json`) to demonstrate offline `VALID` vs `INVALID` checks without touching production records. See `docs/samples/README.md` and `docs/TRUST_ANCHORS_AND_KEY_ROTATION.md`.

---

## Honest Limitations Disclosure (Judge Summary)
- **Single Witness:** Current deployment has one separately deployed Witness (`btl-witness`), not a multi-witness quorum.
- **Authority-Boundary Monitor:** The integrity monitor runs within the Authority service/database boundary.
- **Integrity ≠ Original Truth:** Cryptographic verification proves integrity and inclusion, not the factual truth of the originally submitted information.
- **Offline Freshness:** Offline verification cannot establish whether a newer amendment or revocation exists after the trusted checkpoint.
- **Synthetic Benchmark & Attack Scope:** The 100K Merkle benchmark is a local synthetic in-memory benchmark (not a production load test), and the 1,000-case attack result (`seed=2027`) applies to the deterministic synthetic test suite.
