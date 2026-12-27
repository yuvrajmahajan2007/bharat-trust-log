# Bharat Trust Log — Final Government Presentation Outline (14 Slides)

> **Status:** Independently developed prototype. **GO** for supervised local synthetic-data demonstration; **NO-GO** for production or real government data.

---

### Slide 1 — Title & Prototype Disclaimer
- **Key Points:** Bharat Trust Log — Common Trust & Verification Infrastructure for Government Records; independently developed prototype; synthetic data only; no official approval or certification.
- **Suggested Visual:** Navy-and-teal title banner with prototype disclaimer callout box.

### Slide 2 — The Problem: Silent Alteration & Verification Friction
- **Key Points:** Mutable databases hide silent edits/deletions; citizens cannot easily detect superseded or revoked records; single-server logs cannot detect tail truncation.
- **Suggested Visual:** Comparison graphic: *Mutable Database (Silent Edit)* vs. *Append-Only Transparency Log*.

### Slide 3 — Proposed Solution: Append-Only Transparency Log
- **Key Points:** Inspired by Certificate Transparency (not a cryptocurrency blockchain); records are hashed, signed, chained, and externally checkpointed without exposing PII on a public blockchain.
- **Suggested Visual:** 4-pillar icon row (`SHA-256`, `Ed25519`, `Merkle Tree`, `Independent Witness`).

### Slide 4 — Prototype System Architecture (Implemented Today)
- **Key Points:** Next.js UI (`EN | हिन्दी`) → FastAPI Authority (`8000`) → Record Store + `witness_delivery_queue` → HMAC-SHA256 + Nonce Auth → Witness Service (`8001`) → Separate Witness DB.
- **Suggested Visual:** Architecture diagram from `docs/SYSTEM_ARCHITECTURE.md`.

### Slide 5 — How a Record Is Cryptographically Committed
- **Key Points:** Deterministic canonicalization → SHA-256 `document_hash` → `previous_hash` chain link → Ed25519 signature → Merkle Tree root (`0x00` leaf / `0x01` node prefixes).
- **Suggested Visual:** Step-by-step data flow diagram showing fields transforming into hash + signature + Merkle leaf.

### Slide 6 — Department Issuance & QR Generation (Live Demo)
- **Key Points:** Officer submits synthetic record on `/department`; receives `BTL-2026-...` ID, cryptographic receipt, and 160x160 PNG QR code. *(Note: Officer auth is a future pilot requirement.)*
- **Suggested Visual:** Screenshot of `/department` issuance receipt and QR code.

### Slide 7 — Citizen Verification & Scope of Proof (Live Demo)
- **Key Points:** Citizen scans QR or enters Record Number/Hash on `/verify`; verifies Ed25519 signature, Merkle inclusion proof, and chain link; explicit notice that cryptography proves **integrity/origin, not factual truth**.
- **Suggested Visual:** Screenshot of `/verify` showing green `CRYPTOGRAPHICALLY VALID` checks and `Scope of Verification` box.

### Slide 8 — Linked Amendments, Revocations & Version History
- **Key Points:** Original records are never overwritten; `AMENDED` and `REVOKED` entries link via `parent_record_number`; verifying an older record displays an amber `Version Notice`.
- **Suggested Visual:** Chain diagram (`v1 ISSUED` ← `v2 AMENDED`) + `/history` screenshot.

### Slide 9 — Auditor Console, Checkpoints & Witness Receipts
- **Key Points:** `/auditor` shows System Health, Authority & Witness key fingerprints, Latest Authority & Witnessed Checkpoints, `RECEIPT VERIFIED` status, and full-log tamper alerts (`HASH_TAMPERING_DETECTED`, `ROLLBACK_DETECTED`).
- **Suggested Visual:** Screenshot of `/auditor` System Health & Checkpoint comparison cards.

### Slide 10 — Resilience: Witness Offline Queue & Safe Demo Reset
- **Key Points:** Persistent `witness_delivery_queue` with exponential backoff and strict `checkpoint_seq` ordering; safe local-only demo epoch rotation preserves all prior Witness evidence and creates dual JSON backups.
- **Suggested Visual:** State flow diagram (`PENDING` → `RETRYING` → `WITNESSED` / `FAILED`).

### Slide 11 — Security Safeguards & Current Prototype Limitations
- **Key Points:** Separate Authority/Witness Ed25519 keys, HMAC + nonce replay guard, HTTPS enforcement in production; **honest gaps:** no officer auth (`SEC-01`), local same-host Witness (`SEC-02`), non-RFC-9162 prefix proofs (`SEC-03`), in-memory nonce cache (`SEC-04`), SQLite/dev keys (`SEC-05`).
- **Suggested Visual:** Two-column table: *Implemented Safeguards* vs. *Required Before Pilot (`SEC-01`–`SEC-06`)*.

### Slide 12 — Multi-Department Vision (Proposed Future Architecture)
- **Key Points:** Supports 8 departmental domains (Revenue & Land, Municipal, Transport, Education, Health, Food & Civil Supplies, Home & Police, Public Works) with **no shared unrestricted PII database**, per-department keys, and common `/verify` interface.
- **Suggested Visual:** Federated multi-tenant diagram: 8 isolated department logs → Common Verification Gateway → Independent Witness Trust Domains.

### Slide 13 — Phased Adoption Roadmap & Pilot Proposal
- **Key Points:** Stage 1: Two-host synthetic sandbox → Stage 2: Officer auth + KMS/HSM + Redis → Stage 3: Non-PII public-order pilot after legal/security sign-off; additive exit/rollback plan.
- **Suggested Visual:** 3-stage horizontal roadmap chevron diagram.

### Slide 14 — Discussion & Next Steps
- **Key Points:** Identify 1 candidate department and 1 non-sensitive record type for a synthetic two-VM sandbox; review `SECURITY_GAP_REGISTER.md` and `GOVERNMENT_PILOT_PROPOSAL.md`.
- **Suggested Visual:** Decision checklist card (*Sandbox Candidate*, *Witness Host*, *Security Review*).
