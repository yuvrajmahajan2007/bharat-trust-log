# Sprint 6 — Grand Finale 4–5 Minute Demo Script (INCURSION 2027)

**Narrative Arc:** Problem → Solution → Innovation → Live Proof → Impact  
**Live Endpoints:** `http://localhost:3000` | Authority `127.0.0.1:8000` | Witness `127.0.0.1:8001`  
**Rule:** Do not mutate the 9 preserved demo records during the live pitch.

---

## 0:00 – 0:45 | 1. Problem & Solution (`/`)
- **UI Action:** Open `http://localhost:3000`.
- **Expected Outcome:** Shows prototype disclaimer, **9** synthetic records, **HEALTHY** integrity status, **ONLINE** Independent Witness, **0** pending/failed queue items.
- **Narration:**  
  *"Every year, citizens and banks struggle to verify whether a government certificate or land extract is authentic—or whether a database record was silently backdated or deleted. Blockchains add heavy consensus and risk exposing PII. Bharat Trust Log solves this using Certificate-Transparency-style cryptography: SHA-256 hash chaining, Ed25519 signatures, an append-only Merkle Tree, and an Independent Witness."*
- **UI Action:** Click the **हिंदी (Hindi)** language toggle in the navbar, pause 2 seconds, switch back to **English**.
- **Expected Outcome:** Entire UI translates cleanly into Hindi without breaking layout or translating cryptographic hashes.

## 0:45 – 1:45 | 2. Privacy-Preserving Citizen Verification & Printable Certificate (`/verify`)
- **UI Action:** Navigate to `/verify`. Enter `BTL-2026-000001` (or paste its QR verification URL into the QR Helper) and click **Verify Authenticity**.
- **Expected Outcome:** Verification returns **VALID**, showing SHA-256 digest, Ed25519 signature, and Merkle inclusion proof—while `recipient_name` is masked/redacted on public APIs.
- **UI Action:** Click **Generate Verified Certificate**.
- **Expected Outcome:** Renders a printable verified certificate with QR verification code and an explicit note that cryptographic verification proves **integrity since issuance**, not external factual truth.

## 1:45 – 2:45 | 3. Innovation: Zero-Trust Offline WebCrypto Verification (`/verify`)
- **UI Action:** Download `.btl-proof.json` for `BTL-2026-000001` (or paste a pre-downloaded bundle into **Verify Offline (In-Browser)**) and run offline verification.
- **Expected Outcome:** Browser WebCrypto verifies SHA-256, Ed25519, Merkle inclusion, and Witness receipt locally—returning `VALID` with pinned trust anchors (or `INCOMPLETE / UNTRUSTED` if trust anchors are removed).
- **Narration:**  
  *"Even if the government server is completely offline or untrusted, the citizen's browser mathematically verifies the entire proof bundle locally."*

## 2:45 – 3:45 | 4. Live Proof: Independent Witness & RFC 9162 Consistency Inspector (`/auditor`)
- **UI Action:** Navigate to `/auditor`. Point to **Authority Checkpoint**, **Independently Witnessed Checkpoint**, and **Witness Receipt Verified (`true`)**.
- **UI Action:** In the **Interactive RFC 9162 Consistency Inspector**, select two checkpoints and click **Inspect Consistency**.
- **Expected Outcome:** Displays the `SUBPROOF` hash transitions and `VALID` consistency verification.
- **Narration:**  
  *"If an insider ever truncates the log or shows two citizens different histories, the Independent Witness rejects the rollback or fork with 409 Conflict."*

## 3:45 – 4:30 | 5. Benchmarks, Security Evidence & Honest Impact
- **Narration:**  
  *"In our isolated security suite (78 passing tests), we prove detection of record tampering, invalid signatures, Merkle tampering, rollbacks, and split-views. On benchmarks, 64-leaf Merkle verification takes 0.020 ms median and dual Ed25519 checkpoint + receipt verification takes 0.695 ms. We are transparent about what's next before a real pilot: PostgreSQL 16 cluster validation, two-host mTLS, KMS/HSM key custody, and departmental SSO."*

---

## Live-Service Failure Fallbacks
- **If Frontend (`3000`) lags:** Show Swagger/OpenAPI or `pre_demo_healthcheck.py` JSON output directly.
- **If Authority (`8000`) drops:** Immediately pivot to **Verify Offline (In-Browser)** on `/verify` using a pre-saved `.btl-proof.json` file—proving offline verification works even when the server is down!
- **If Witness (`8001`) drops:** Show `/auditor` displaying `UNREACHABLE` + persistent retry queue behavior—turning it into a live demonstration of honest fail-closed telemetry.
