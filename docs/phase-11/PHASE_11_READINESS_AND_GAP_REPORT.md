# Phase 11 — Readiness & Gap Report

**Candidate Use Case:** Maharashtra Revenue & Land Records Department — *Land Record Extract Verification and Amendment History*  
**Status:** Proposed first pilot candidate only (not approved, endorsed, or integrated).

---

## 1. Current Prototype Capabilities Relevant to This Use Case
- **Canonical SHA-256 + Ed25519 + Merkle Tree:** Verified across 32 automated backend tests (`PHASE_9_FINAL_AUDIT.md`).
- **Linked Amendment & Revocation History:** `ISSUED` → `AMENDED` / `REVOKED` via `parent_record_number` and `version`, with amber `Version Notice` on `/verify`.
- **QR Code Generation & Citizen Verification:** PNG QR codes and `/verify` portal with explicit `Scope of Verification` notice (integrity/origin, not factual ownership).
- **Independent Witness & Retry Queue:** Separate Witness DB & Ed25519 keypair, HMAC-SHA256 + nonce replay protection, signed acceptance receipts, and persistent `witness_delivery_queue`.
- **Bilingual UI (`EN | हिन्दी`) & Safe Local Demo Reset:** Verified in live browser rehearsal.

---

## 2. Capabilities Not Implemented Yet
- Departmental officer authentication and RBAC (`SEC-01`).
- Multi-tenant database isolation and per-department key registry (`MULTI_TENANT_SECURITY_MODEL.md`).
- Versioned schema validation (e.g., `revenue.land_extract.v1`).
- Departmental webhook / outbox integration adapters.
- KMS/HSM key custody (`SEC-05`), mTLS (`SEC-06`), Redis nonce store (`SEC-04`), and RFC 9162 compact `SUBPROOF` (`SEC-03`).

---

## 3. Security & Deployment Blockers
1. **Unauthenticated Issuance (`SEC-01`):** Must be resolved before any departmental sandbox with real officers.
2. **Same-Host Witness (`SEC-02`):** Must be deployed on two separate hosts with PostgreSQL 16 and HTTPS before any multi-user sandbox.
3. **Local Dev Keys & SQLite (`SEC-05`):** Must migrate to PostgreSQL + KMS/HSM.
4. **In-Memory Nonce Cache (`SEC-04`):** Must migrate to Redis or DB-backed nonce store.

---

## 4. Legal, Privacy & Departmental Approvals Required
- Departmental sponsor approval for a synthetic-data sandbox.
- Legal and privacy impact assessment confirming data minimization and non-replacement of statutory land-record systems.
- Formal IT security / VAPT / CERT-In compliance clearance prior to any real-data consideration.

---

## 5. Readiness Assessment & Explicit Stage-by-Stage GO / NO-GO

| Stage | Verdict | Rationale |
| --- | --- | --- |
| **Supervised Local Synthetic-Data Demonstration** | **GO** | Verified in Phase 9 (`32/32` pytest, `next build` 0, `6/6` routes 200, live browser rehearsal). |
| **Phase A — Stakeholder Discovery** | **GO** | Strategy, discovery guide, and presentation package are ready. |
| **Phase B — Two-Host Synthetic Proof of Concept** | **CONDITIONAL GO** | Ready once two separate VMs, PostgreSQL 16, and TLS certificates are provisioned. |
| **Phase C/D — Departmental Sandbox Pilot (Authenticated)** | **NO-GO (Blocked)** | Blocked until `SEC-01`, `SEC-02`, `SEC-04`, `SEC-05` are implemented and approved. |
| **Production / Real Land-Record Data** | **NO-GO** | Blocked pending full security hardening, legal/privacy sign-off, and statutory security audit. |
