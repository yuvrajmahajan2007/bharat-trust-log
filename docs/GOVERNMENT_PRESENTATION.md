# Bharat Trust Log — Government Prototype Presentation

> **Prototype Disclaimer:** Bharat Trust Log is an independently developed **technical prototype and proof-of-concept**. It is **not** officially approved, certified, endorsed, or integrated with any government department. All records shown in this presentation are synthetic.

---

## Slide 1 — Title & Prototype Disclaimer
- **Project:** Bharat Trust Log — *A National Transparency Log for Government Records (Prototype)*
- **Purpose:** Demonstrate how append-only cryptographic transparency logs can make public records tamper-evident and independently verifiable.
- **Status:** Local proof-of-concept (`PASS WITH LIMITATIONS` for supervised demonstration; not production-ready).

---

## Slide 2 — The Problem: Trust, Traceability & Document Verification
- Conventional portals store records in mutable databases where silent edits or deletions are hard to detect externally.
- Citizens and third parties often cannot tell whether a document has been amended or revoked after issuance.
- Even when documents are digitally signed, a single compromised server could truncate or rewrite its own log without external detection.

---

## Slide 3 — Proposed Solution: Bharat Trust Log
- An **append-only transparency log** (inspired by Certificate Transparency, not a public cryptocurrency blockchain).
- **Verified Prototype Capabilities:**
  - Canonical **SHA-256** hashing and **Ed25519** digital signatures.
  - **Merkle Tree** inclusion proofs and **QR code** verification.
  - Linked **amendments (`AMENDED`)** and **revocations (`REVOKED`)** instead of overwriting records.
  - Separate **Witness service** with signed acceptance receipts and persistent retry queue.

---

## Slide 4 — How a Record Is Cryptographically Committed
1. Department submits record fields (title, department, category, issuing authority, summary).
2. System creates a deterministic JSON payload including `log_index`, `previous_hash`, `version`, and `record_action`.
3. **SHA-256** computes a unique 64-character fingerprint (`document_hash`).
4. **Ed25519** signs that hash with the Authority's private key.
5. The hash is appended to the **Merkle Tree**, producing a new `merkle_root_at_issue`.

---

## Slide 5 — Authority, Witness & Citizen Verification Architecture
- **Next.js Frontend (`EN | हिन्दी`)** connects to the **FastAPI Authority Backend** (`port 8000`).
- **Authority** stores records, signed checkpoints, and a persistent `witness_delivery_queue`.
- **Independent Witness** (`port 8001`) has its **own database** and **own Ed25519 keypair**, authenticates requests via HMAC-SHA256 + timestamp + nonce, and returns signed acceptance receipts.
- *(Prototype Note: In the local demo, both services run on the same machine rather than separate administrative domains.)*

---

## Slide 6 — Certificate Issuance & QR Verification Workflow
1. Officer issues a synthetic certificate on `/department`.
2. System returns the `BTL-2026-...` record number, cryptographic receipt, and a PNG **QR code**.
3. Citizen opens the QR verification URL (`/verify?record=...&hash=...`).
4. Portal verifies: **Ed25519 Signature & Hash**, **Merkle Inclusion Proof**, and **Hash Chain Link**.
5. Portal displays an explicit **Scope of Verification** notice: cryptography proves integrity and origin, *not* factual truth.

---

## Slide 7 — Amendment, Revocation & Version History
- Original records are **never** overwritten or deleted.
- Corrections are issued as `AMENDED` (or `REVOKED`) entries linked via `parent_record_number` and `version`.
- Verifying an older record displays an amber **Version Notice** linking directly to the newer `AMENDED` or `REVOKED` entry.
- `/history` displays the complete reverse-chronological chain of versions.

---

## Slide 8 — Auditor Dashboard, Checkpoints & Witness Receipts
- `/auditor` provides a **System Health & Reliability** panel (Authority API, Database, Witness connectivity, Receipt verification).
- Displays Authority & Witness Ed25519 key fingerprints, sanitized Witness URL, Latest Authority Checkpoint, and Latest Witnessed Checkpoint (`RECEIPT VERIFIED`).
- Full-log integrity scanner detects `HASH_TAMPERING_DETECTED`, `SEQUENCE_GAP_OR_REORDER`, `CHAIN_LINK_MISMATCH`, `INVALID_ED25519_SIGNATURE`, and `ROLLBACK_DETECTED`.

---

## Slide 9 — Security & Privacy Safeguards
- **Data Minimization:** Synthetic demonstration data only; no real citizen PII is stored or written to any public ledger.
- **Key Separation:** Authority and Witness maintain independent Ed25519 keypairs; private keys and `WITNESS_SHARED_SECRET` are never exposed in APIs or frontend bundles.
- **Transport Hardening:** HTTPS is enforced for non-local production Witness URLs; service calls use HMAC-SHA256 with a 300s replay window and nonce cache.
- **Safe Demo Reset:** `POST /api/v1/demo/reset` is blocked (`403`) in production and creates a JSON backup before resetting dev demo data.

---

## Slide 10 — Current Limitations & Unresolved Risks
- **No Officer Authentication:** Issuance (`POST /api/v1/records`) is currently unauthenticated in the prototype (`SEC-01`).
- **Same-Host Local Witness:** Local demo runs Authority and Witness on `127.0.0.1` with SQLite (`SEC-02`, `SEC-05`).
- **Not Full RFC 9162 Compact Proofs:** Witness verifies prefix continuity via `leaf_hashes` (`PREFIX_ROOT_VERIFIED`) due to odd-node duplication in the Merkle tree (`SEC-03`).
- **In-Memory Nonce Cache:** Witness replay nonce cache resets on restart (`SEC-04`).
- **Not Certified:** No statutory, CERT-In, or government security accreditation has been conducted.

---

## Slide 11 — Proposed Limited Pilot (Concept)
- **Phase 1 (Synthetic Sandbox):** Deploy Authority and Witness on two separate VMs with PostgreSQL and HTTPS using synthetic data only.
- **Phase 2 (Hardening & Auth):** Add departmental SSO/mTLS officer authentication, KMS/HSM keys, and Redis nonce storage.
- **Phase 3 (Controlled Non-PII Evaluation):** Evaluate with non-sensitive public-order metadata under department supervision and legal/security review.

---

## Slide 12 — Conclusion & Discussion
- **Summary:** The prototype demonstrates practical, tamper-evident record history, citizen QR verification, and witness-backed rollback detection.
- **Next Step:** Department technical review of architecture, security gap register, and sandbox pilot scope.
