# Sprint 5 — 4–5 Minute Judge Demo Script (INCURSION 2027)

**Target Duration:** 4.5 minutes  
**Live URLs:** Frontend `http://localhost:3000` | Authority `http://127.0.0.1:8000` | Witness `http://127.0.0.1:8001`  
**Demo Dataset:** 9 preserved synthetic government records (`BTL-2026-000001` .. `BTL-2026-000009`), `HEALTHY`, Witness `ONLINE`.

---

## Minute 0:00 – 0:45 | Problem & Architecture Overview (`/`)
1. Open `http://localhost:3000` and point out the **Prototype Disclaimer** and live telemetry: **9 synthetic records**, `HEALTHY` integrity status, and `ONLINE` Independent Witness.
2. **Key message:** *"Government certificates and land extracts are easy to forge and hard to audit for silent backdating or deletion. Bharat Trust Log combines SHA-256 commitments, Ed25519 signatures, an append-only Merkle Tree with RFC 9162 consistency proofs, and an Independent Witness that detects rollbacks and split-views."*
3. Toggle **English → हिंदी (Hindi)** in the top navbar to show full bilingual citizen accessibility, then switch back (or stay in Hindi briefly on `/verify`).

## Minute 0:45 – 1:45 | Privacy-Preserving Citizen Verification & Printable Certificate (`/verify`)
1. Navigate to `/verify`.
2. Show the **QR Verification URL Helper** (or enter `BTL-2026-000001`) and click **Verify Authenticity**.
3. Highlight:
   - **Privacy-by-design:** `recipient_name` is masked/redacted on public endpoints, while cryptographic verification (`SHA-256`, `Ed25519`, Merkle inclusion proof, and signed Witness receipt) passes.
   - Click **Generate Verified Certificate** to show the printable certificate with QR verification link.
   - Mention clearly: *"Cryptographic verification proves integrity since issuance—not factual truth of external facts."*

## Minute 1:45 – 2:45 | Zero-Trust Offline WebCrypto Verification (`/verify`)
1. Download the `.btl-proof.json` bundle for `BTL-2026-000001` (or paste it into **Verify Offline (In-Browser)**).
2. Explain: *"Even if the government server is offline or compromised, the citizen's browser verifies SHA-256, Ed25519, Merkle inclusion, and Witness receipt using WebCrypto against pinned trust anchors."*
3. Point out the three-state honesty model: `VALID`, `INVALID`, and `INCOMPLETE / UNTRUSTED` (when trust anchors are missing, it never fakes `VALID`).

## Minute 2:45 – 3:45 | Independent Witness & RFC 9162 Consistency Inspector (`/auditor`)
1. Navigate to `/auditor`.
2. Show **Authority Checkpoint**, **Independently Witnessed Checkpoint**, and **Witness Receipt Verified (`true`)**.
3. Use the **Interactive RFC 9162 Consistency Inspector** to compare two checkpoints and display the actual `SUBPROOF` hash transitions proving append-only growth without history rewriting.

## Minute 3:45 – 4:30 | Security Evidence, Benchmarks & Honest Limitations
1. Briefly summarize the isolated security test suite (`pytest`) proving detection of record tampering, invalid Ed25519 signatures, Merkle proof tampering, rollback (`409 Conflict`), and split-view forks.
2. Cite measured local benchmarks: `0.020 ms` median Merkle inclusion verification (64 leaves), `0.695 ms` median dual Ed25519 checkpoint + receipt verification, `6.911 ms` in-process record verify.
3. Close honestly: *"This is a working, tested prototype. Production deployment requires PostgreSQL 16, two-host mTLS, external KMS/HSM key custody, and departmental SSO."*
