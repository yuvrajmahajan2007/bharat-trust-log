# Bharat Trust Log — Multi-Department Vision (Architecture Proposal)

> **Scope Notice:** This document describes a **proposed future architecture**. The current Bharat Trust Log prototype is a single-authority, single-node demonstration system using synthetic data only; it does **not** currently implement multi-tenancy, departmental authentication, or production integrations.

---

## A. Features Currently Implemented (Prototype Baseline)
- Single-authority FastAPI backend (`app/`) with SHA-256 canonical hashing, Ed25519 signatures, and Merkle Tree inclusion proofs.
- Linked `ISSUED`, `AMENDED`, and `REVOKED` versioning.
- Separate Witness service (`witness/`) with its own Ed25519 identity, HMAC-SHA256 + nonce replay protection, signed acceptance receipts, and persistent retry queue.
- Bilingual (`EN | हिन्दी`) Next.js UI and QR verification.

---

## B. Proposed Multi-Department Architecture

### Target Departments & Illustrative Record Types
1. **Revenue and Land Records:** Land mutation extracts, Khatauni/Record of Rights, encumbrance certificates, revenue court orders.
2. **Municipal Administration:** Birth/death certificates, trade licences, building plan sanctions, property tax receipts.
3. **Transport:** Vehicle fitness certificates, permit approvals, driving licence verification metadata, challan disposal orders.
4. **Education:** University degree credentials, board marksheets, scholarship sanction orders, affiliation certificates.
5. **Health:** Clinical establishment licences, medical fitness/vaccination certificates, drug manufacturing permits.
6. **Food and Civil Supplies:** Ration card entitlement metadata, Fair Price Shop licences, foodgrain allocation orders.
7. **Home and Police Administration:** Police clearance certificates (PCC), arms licence renewals, character verification metadata, public safety NOCs.
8. **Public Works and Other Departments:** Tender awards, work completion certificates, utilization certificates, RTI Act 2005 replies.

### Core Architectural Principles
- **No Shared Unrestricted PII Database:** Each department retains its own isolated operational database/schema; the transparency layer stores **canonical hashes, Merkle commitments, and minimal public/authorized metadata**—never unrestricted cross-department personal data.
- **Per-Department Tenant Isolation & Identities:** Every department operates as a distinct `tenant_id` / `log_id` with its own Ed25519 signing keypair and independent Merkle Tree.
- **Common Verification Interface:** Citizens and verifiers use one unified verification portal (`/verify`) that routes verification by `tenant_id` / `record_number` and resolves the department's registered public key.
- **Explicit Cross-Department Verification:** Cross-department lookups (e.g., Transport verifying a Health medical fitness certificate) occur **only** via explicitly authorized, audited API policies—never via open database joins.
- **Independent Witness Trust Domains:** Multiple independent Witness nodes (operated by audit bodies, state data centers, or academic partners) co-sign checkpoints across departmental logs.

---

## C. Requirements for Future Government-Approved Pilots
1. Formal departmental sponsorship, legal/privacy impact assessment, and statutory compliance review.
2. Departmental SSO/OIDC or mTLS officer authentication (`SEC-01`) and RBAC.
3. Isolated per-department PostgreSQL databases + KMS/HSM key custody (`SEC-05`).
4. Multi-host HTTPS deployment with external Witness nodes (`SEC-02`) and Redis-backed replay protection (`SEC-04`).

---

## Phased Adoption Roadmap & Risks

| Phase | Scope | Key Risks & Mitigations |
| --- | --- | --- |
| **Phase 1: Synthetic Sandbox** | 1 department, synthetic data, 2-host PostgreSQL + Witness | *Risk:* Scope creep into real PII → *Mitigation:* Strict synthetic-only policy. |
| **Phase 2: Non-PII Public Orders** | Public tenders, gazettes, RTI replies (1–2 departments) | *Risk:* Legacy workflow friction → *Mitigation:* Additive REST/webhook adapter. |
| **Phase 3: Multi-Department Federation** | Per-department keys, isolated DBs, shared `/verify` UX | *Risk:* Key compromise → *Mitigation:* HSM/KMS + key rotation + Witness alerts. |
| **Phase 4: Cross-Department Attestation** | Explicitly authorized inter-department verification | *Risk:* Unauthorized data correlation → *Mitigation:* Hash-only proofs + consent/policy gates. |
