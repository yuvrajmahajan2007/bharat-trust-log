# Government Pilot Proposal (Concept Note)

> **Prototype Notice:** Bharat Trust Log is an independently developed prototype. This proposal outlines a conceptual, limited-scope evaluation and does not represent an approved government project, budget, or legal commitment.

---

## 1. Pilot Objective
Evaluate whether an append-only cryptographic transparency log with an independent Witness improves tamper-evidence, version traceability, and public verification speed in a controlled departmental sandbox—before any consideration of real citizen data or wider rollout.

## 2. Suggested Limited Scope
- **No Statewide or Production Rollout:** Limit the pilot to **one** participating department and **one** non-sensitive document category (e.g., public circulars, tender award notices, or synthetic certificates).
- **Synthetic Data First:** Conduct Stage 1 entirely with synthetic records before any real-data legal/security review.

## 3. Proposed Participating Roles
- **Departmental Issuing Officers:** Issue and amend records through an authenticated portal.
- **Technical Operations Team:** Manage Authority API, PostgreSQL database, backups, and TLS certificates.
- **Independent Audit / Witness Host:** Operate the separate Witness service under a distinct administrative boundary.
- **Public / Internal Verifiers:** Test QR and record-number verification workflows.

## 4. Department-Controlled Authorization (Required Prerequisite)
Before any pilot with real departmental users:
- Integrate officer authentication (e.g., OAuth2/OIDC or mTLS) and role-based access control (`SEC-01`).
- Ensure only authorized officers can issue, amend, or revoke records.

## 5. Security & Legal Review Requirements
- Formal security assessment addressing all items in `docs/SECURITY_GAP_REGISTER.md` (`SEC-01` through `SEC-06`).
- Legal and privacy review confirming data minimization (storing hashes/metadata rather than sensitive PII) and compliance with applicable IT/records retention policies.

## 6. Independent Infrastructure Requirements
- **Authority Server:** Separate VM/container with PostgreSQL 16 and KMS/HSM-backed Ed25519 keys.
- **Witness Server:** Separate VM/container in an independent administrative domain, with its own PostgreSQL database, own Ed25519 keypair, HTTPS reverse proxy, and Redis-backed nonce cache.

## 7. Success Metrics
- 100% of issued/amended pilot records verifiable via QR/Record Number.
- 100% of simulated tampering, deletion, and rollback scenarios detected by the Auditor integrity scanner.
- Successful ordered recovery of queued checkpoints after simulated Witness downtime.

## 8. Risks & Mitigations
- **Risk:** Officer key compromise or unauthorized issuance → **Mitigation:** Require officer auth + KMS/HSM before pilot; use Witness to detect retroactive log rewrites.
- **Risk:** Witness downtime blocks operations → **Mitigation:** Persistent `witness_delivery_queue` with exponential backoff allows Authority to continue while queuing checkpoints for ordered delivery.

## 9. Exit & Rollback Plan
- Because the pilot runs as an additive transparency layer alongside existing departmental systems, the department can halt the pilot at any time by disabling issuance sync and archiving the PostgreSQL record and witness databases without disrupting existing legacy portals.

## 10. Estimated Implementation Stages (No Unverified Costs/Timelines)
- **Stage 1 — Synthetic Two-Host Sandbox:** Deploy Authority + Witness on separate VMs with PostgreSQL and HTTPS; validate with synthetic data.
- **Stage 2 — Security Hardening:** Implement officer authentication, KMS/HSM key storage, and Redis nonce store.
- **Stage 3 — Supervised Evaluation & Review:** Conduct departmental technical/security review and decide whether further integration is warranted.
