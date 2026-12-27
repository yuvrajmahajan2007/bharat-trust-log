# Sprint 6 — Complete Finalist Readiness Audit (INCURSION 2027)

**Project:** Bharat Trust Log (`C:\Users\yuvra\.gemini\antigravity\scratch\bharat-trust-log`)  
**Scope:** Evidence-based evaluation of prototype strengths, weaknesses, unverified claims, missing demo evidence, and live demonstration failure points.

---

## 1. Strongest Differentiating Features
1. **Zero-Trust Offline WebCrypto Verification:** Citizens can download `.btl-proof.json` bundles and verify SHA-256, Ed25519 signatures, Merkle inclusion proofs, and Witness acceptance receipts directly in-browser via WebCrypto—with a three-state honesty model (`VALID`, `INVALID`, `INCOMPLETE / UNTRUSTED`) that refuses to pass without pinned trust anchors.
2. **Independent Witness + Rollback/Fork Protection + Persistent Retry Queue:** Separate Witness service (`witness/witness.db`) with its own Ed25519 identity, persistent DB nonce replay protection, monotonic `checkpoint_seq` / `tree_size` enforcement (`409 Conflict` on rollback or split-view), and exponential-backoff retry queue.
3. **Interactive RFC 9162 Consistency Inspector (`/auditor`):** Visualizes `SUBPROOF` hash transitions between two signed checkpoints to prove append-only history without silent rewriting.
4. **Privacy-Preserving Public Redaction:** Public `/api/v1/records*` and `.btl-proof.json` endpoints mask `recipient_name` while preserving full cryptographic verifiability; authenticated department officers retain authorized access via RBAC.
5. **Bilingual English / Hindi Citizen UX & Printable Verified Certificate:** Full English and Hindi (`हिंदी`) UI with persisted language preference, QR URL verification helper, and printable verified certificates.

---

## 2. Weaknesses Judges May Notice
1. **Localhost Single-Machine Demo:** Both Authority (`127.0.0.1:8000`) and Witness (`127.0.0.1:8001`) run on the same workstation during the live demo, which is not geographically or administratively independent.
2. **SQLite Demo Storage:** The live 9-record demo runs on SQLite rather than a live PostgreSQL 16 cluster.
3. **Local Key Files Instead of Live KMS/HSM:** `KeyProvider` abstraction exists, but live signing uses local Ed25519 key files rather than a hardware HSM or cloud KMS.
4. **No Live Government SSO/OIDC:** Officer login uses local scrypt-hashed accounts and RBAC rather than e-Pramaan / NIC SSO.
5. **Checkpoint vs. Latest Record Gap in Live Demo:** In the preserved 9-record demo dataset, `total_records` is `9`, while the latest witnessed checkpoint covers `tree_size: 7` (from `2026-12-17`). Judges inspecting `/auditor` closely may ask why `tree_size` is `7` instead of `9` (records 8–9 were issued later during acceptance testing without forcing a new checkpoint sync).

---

## 3. Unverified Technical Claims (Must Not Be Claimed)
- Live PostgreSQL 16 migration execution (`test_postgresql_live_migration_and_write` is skipped locally because PostgreSQL 16 / Docker is not installed).
- Live two-host cross-network HTTPS/mTLS deployment (tested via local TLS/mTLS unit/integration tests, not two physical servers).
- External KMS/HSM signing (`ExternalKmsHsmAdapter` fails closed by design until configured).
- Official government approval, Mahabhulekh integration, or legal certification.

---

## 4. Missing Demo Evidence / Potential Live Failure Points
1. **Port / Process Drift:** If any of ports `3000`, `8000`, or `8001` stops before judging, live verification fails. *Mitigation:* Run `backend/tests/pre_demo_healthcheck.py` 10 minutes before presenting.
2. **Accidental DB Mutation During Demo:** Creating/amending records on the live demo changes `total_records` from `9`. *Mitigation:* Use read-only workflows (`/verify`, offline `.btl-proof.json`, `/auditor` RFC 9162 inspector, `/history`, language toggle) during the 4.5-minute pitch; show issuance/tampering via the automated `pytest` output or isolated test run if requested.
3. **Network / Browser Cache:** Always open `http://localhost:3000` in a clean window and test the Hindi/English toggle beforehand.
