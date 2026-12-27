# Bharat Trust Log — Final Demo Quick Reference (4–5 Minutes)

**Live URLs:** Frontend `http://localhost:3000` | Authority `http://127.0.0.1:8000` | Witness `http://127.0.0.1:8001`  
**Pre-Demo Check:** `cd backend; .\.venv\Scripts\python.exe tests\pre_demo_healthcheck.py` → Expect `"overall_ready": true` (`8/8` `PASS`).

---

## Live Demo Sequence (Read-Only on Preserved 9-Record Dataset)

| Time | Page / Action | Expected Outcome & Judge Takeaway |
|---|---|---|
| **0:00 – 0:45** | Open `/` → point out **Prototype Disclaimer**, **9** records, **HEALTHY** status, **ONLINE** Witness (`seq=10, tree_size=9`). Click **हिंदी (Hindi)** toggle in navbar, then switch back to **English**. | Proves live health, Independent Witness sync, and full bilingual citizen accessibility without breaking cryptographic identifiers. |
| **0:45 – 1:45** | Go to `/verify` → enter `BTL-2026-000001` (or paste its QR verification URL into QR Helper) → click **Verify Authenticity** → click **Generate Verified Certificate**. | Shows `VALID` online verification, `recipient_name` masked on public APIs (privacy-by-design), printable Verified Certificate with QR, and integrity-vs-truth disclaimer. |
| **1:45 – 2:45** | On `/verify` → download `.btl-proof.json` for `BTL-2026-000001` → use **Verify Offline (In-Browser)** with pinned trust anchors. | Browser WebCrypto verifies SHA-256, Ed25519, Merkle inclusion (`seq=10, tree_size=9`), and Witness receipt locally (`VALID`). Removing trust anchors returns `INCOMPLETE_OR_UNTRUSTED`. |
| **2:45 – 3:45** | Go to `/auditor` → inspect **Authority Checkpoint (`seq=10, tree_size=9`)** and **Witness Receipt Verified (`true`)** → run **RFC 9162 Consistency Inspector** (`size 7 -> 9`). | Shows `SUBPROOF` hash transitions (`proof_len=5`, `VALID`) proving append-only growth without history rewriting. |
| **3:45 – 4:30** | Summarize isolated security tests (`78 passed, 1 skipped`) + benchmarks (`0.020 ms` Merkle, `0.695 ms` dual Ed25519, `6.911 ms` verify) + honest production prerequisites. | Demonstrates engineering rigor and transparency (PostgreSQL 16 live run, two-host mTLS, KMS/HSM, departmental SSO remain post-hackathon steps). |

---

## Live Failure Fallbacks
- **Authority (`8000`) unavailable:** Immediately run **Verify Offline (In-Browser)** on `/verify` using a downloaded `.btl-proof.json`—proving zero-trust client-side verification works even when the server is down.
- **Witness (`8001`) unavailable:** Show `/auditor` reporting `UNREACHABLE` + persistent retry queue (`witness_delivery_queue`) rather than faking acceptance.
