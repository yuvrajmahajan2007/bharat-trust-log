# Competition Demo Runbook — Bharat Trust Log (Incursion 2027)

> **Prototype Disclaimer:** Synthetic demonstration data only. Never run destructive tampering tests on the live database during the demo.

## 5-Minute Live Demonstration Sequence
1. **Home Dashboard (`/`):** Show `HEALTHY` integrity status, anchored synthetic records, active departments, and `Log Node Online`.
2. **Citizen Verification (`/verify`):**
   - Verify a synthetic record (e.g., `BTL-2026-000009`) → show `CRYPTOGRAPHICALLY VALID`, SHA-256 digest, Ed25519 signature, RFC 9162 Merkle inclusion proof, `Claimed Issue Date` status, QR Verification URL Helper, and A4 Verified Certificate.
   - Toggle **EN → हिन्दी → EN** to show full Unicode Hindi localization.
3. **Department Issuance (`/login` → `/department`):**
   - Sign in as `officer.revenue` (`ISSUING_OFFICER`).
   - Show tenant-scoped issuance form including optional **Claimed Issue Date (Backdating Check)**, linked `AMENDED` / `REVOKED` workflow, and `.btl-proof.json` export.
   - Sign out cleanly.
4. **Offline Zero-Trust Verification (`/verify`):**
   - Switch to **Verify Offline (In-Browser)**, load `.btl-proof.json`, and show all WebCrypto SHA-256 / Ed25519 / Merkle / Witness checks passing locally (`VALID`).
5. **Auditor Dashboard (`/login` → `/auditor`):**
   - Sign in as `auditor.demo` (`AUDITOR`).
   - Show live Witness Receipts, **RFC 9162 Consistency Inspector** (`Inspect Consistency` → `VALID`, `Test Tampered Proof` → `INVALID`), and any `CLAIMED_ISSUE_DATE_PRECEDES_LOG_DATE` review alerts.
   - Run the 3 non-destructive **Cryptographic Attack Simulator (Dry-Run)** scenarios (Record Tampering, Split-View/Fork `409 Conflict`, Replay Attack `WitnessUsedNonce`).
6. **History & About (`/history`, `/about`):** Show immutable append-only audit trail and integrity-vs-factual-truth trust boundary.
