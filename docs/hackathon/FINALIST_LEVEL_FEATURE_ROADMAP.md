# INCURSION 2027 — Finalist-Level Feature Roadmap

**Objective:** Elevate Bharat Trust Log from a strong backend/security prototype into an unforgettable, judge-proof finalist demo without breaking existing functionality or the 9-record live DB.

---

## Tier 1 — High Judging Impact, High Feasibility (24-Hour Hackathon Sweet Spot)
1. **Zero-Trust Offline Proof Bundle & In-Browser Verifier (`/verify`):**
   - Backend endpoint `GET /api/v1/records/{id}/proof-bundle` exporting canonical payload, SHA-256 hash, Ed25519 signature + public key, Merkle inclusion proof, and latest Witness receipt.
   - Client-side WebCrypto (`crypto.subtle` SHA-256 + Ed25519) verifier in `/verify` allowing judges to upload/paste a proof bundle and verify it **with the Authority server turned off** or via a "Verify Offline in Browser" toggle.
2. **Privacy-Preserving Public Ledger View (PII Protection):**
   - Mask `recipient_name` on unauthenticated `GET /api/v1/records` / `GET /api/v1/records/{id}` (or add `recipient_commitment` SHA-256 salt) while keeping full fields visible to authenticated same-department officers.
3. **Interactive RFC 9162 Consistency & Witness Inspector (`/auditor`):**
   - Wire `GET /api/v1/audit/consistency` into `/auditor` so judges can pick any `(first_size, second_size)` and inspect the `O(log N)` `SUBPROOF` hashes and Witness receipt signature live.
4. **QR Image Upload / Camera Scan + Printable Verification Certificate (`/verify` & `/department`):**
   - Upload QR PNG or paste QR verification URL directly on `/verify`, plus a clean "Print / Save Verified Extract" view.

## Tier 2 — Polish & Accessibility
5. **Complete Bilingual EN/HI Coverage (`src/lib/i18n.tsx`) & Accessibility Audit:**
   - Translate remaining `/verify`, `/auditor`, `/department`, and `/history` labels, ARIA labels, and keyboard focus states.

## Tier 3 — Post-Hackathon / External Infra (Keep Honest)
- Live PostgreSQL 16 + Two-Host Caddy mTLS + External KMS/HSM + Departmental SSO/OIDC.
