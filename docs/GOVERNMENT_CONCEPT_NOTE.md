# Government Concept Note — Bharat Trust Log

**Title:** Bharat Trust Log — Common Trust & Verification Infrastructure for Government Records  
**Status:** Independently Developed Technical Prototype (**GO** for supervised local synthetic-data demonstration; **NO-GO** for production or real government data)

---

## 1. Executive Summary
Bharat Trust Log is an open, append-only cryptographic transparency log prototype designed to make public records tamper-evident, version-traceable, and instantly verifiable by citizens and auditors. Rather than replacing existing departmental databases, it acts as a verifiable integrity and provenance layer using **SHA-256**, **Ed25519** digital signatures, **Merkle Trees**, **QR codes**, and an **Independent Witness** service.

This concept note outlines both the **verified capabilities of the current local prototype** and a **proposed multi-department architecture** for future, department-approved sandbox pilots.

## 2. Problem Statement
- **Silent Alteration Risk:** Conventional mutable databases make it difficult to externally detect whether historical records were silently edited, backdated, or deleted.
- **Opaque Version History:** When a certificate, licence, or land extract is amended or revoked, citizens and verifiers often cannot tell whether they hold the latest valid version.
- **Single-Server Trust:** Without an external checkpointing Witness, a compromised authority server could truncate its own history without detection.
- **Manual Verification Friction:** Verifying authenticity across departments often requires slow manual follow-up.

## 3. Proposed Solution
- **Currently Implemented (Prototype):**
  - Canonical **SHA-256** hashing, hash-chain linkage (`previous_hash`), and **Ed25519** signatures.
  - Domain-separated **Merkle Tree** inclusion proofs and auto-generated **QR codes**.
  - Linked **amendments (`AMENDED`)** and **revocations (`REVOKED`)** (`parent_record_number`, `version`) with **Version Notices** on verification.
  - Separate **Witness** service with its own database, separate Ed25519 keypair, HMAC-SHA256 + nonce replay protection, signed acceptance receipts, and a persistent retry queue (`witness_delivery_queue`).
  - Bilingual (`EN | हिन्दी`) Next.js interface and full-log integrity scanner.
- **Important Clarification:** Cryptographic verification proves **data integrity and origin**—it does **not** verify the factual truth of underlying claims in a document.

## 4. Public Value & Benefits
- **Citizens:** Instant QR or Record Number verification without relying solely on manual office visits.
- **Departments:** Non-destructive audit trail of issuances, amendments, and revocations alongside existing systems.
- **Auditors:** Continuous cryptographic detection of field tampering, sequence gaps, broken chains, and tail-truncation rollbacks.

## 5. Multi-Department Vision (Proposed Future Architecture)
As detailed in `docs/MULTI_DEPARTMENT_VISION.md`, the long-term vision supports **Revenue & Land Records, Municipal Administration, Transport, Education, Health, Food & Civil Supplies, Home & Police Administration, and Public Works** via:
- Strict per-department tenant isolation (no shared unrestricted PII database).
- Separate per-department Ed25519 identities, versioned schemas, and a common `/verify` interface.
- Cross-department verification only when explicitly authorized.

## 6. Proposed Phased Pilot
1. **Stage 1 (Synthetic Two-Host Sandbox):** One department, synthetic data only, separate Authority and Witness VMs with PostgreSQL 16 and HTTPS.
2. **Stage 2 (Security Hardening):** Officer SSO/OIDC/mTLS authentication (`SEC-01`), KMS/HSM key custody (`SEC-05`), and Redis nonce store (`SEC-04`).
3. **Stage 3 (Non-PII Public-Order Evaluation):** Supervised evaluation on non-sensitive public notices/tenders after legal and security review.

## 7. Current Prototype Limitations
- **Not Implemented Yet:** Multi-tenancy, officer authentication/RBAC (`SEC-01`), KMS/HSM integration (`SEC-05`), mTLS (`SEC-06`), Redis nonce store (`SEC-04`), and RFC 9162 compact `SUBPROOF` without leaves (`SEC-03`).
- **Local Demo Environment:** Authority (`8000`) and Witness (`8001`) run on the same host (`127.0.0.1`) using SQLite.
- **No Certification:** Not audited or certified under CERT-In, ISO, or statutory frameworks.

## 8. Pilot Prerequisites
Resolution of `SEC-01` through `SEC-06` (`docs/SECURITY_GAP_REGISTER.md`), formal departmental authorization, legal/privacy review, and independent infrastructure provisioning.
