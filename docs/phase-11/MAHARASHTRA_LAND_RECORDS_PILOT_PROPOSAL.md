# Maharashtra Revenue & Land Records — Proposed First-Department Pilot Proposal

> **Important Notice:** The **Maharashtra Revenue & Land Records Department** is identified here solely as a **proposed first pilot candidate**. The department has **not** approved, accepted, or agreed to participate in any pilot. This document is a conceptual strategy for discussion only, using synthetic data, and does not claim integration with any official land-record portal or statutory registry.

---

## 1. Problem Statement & Proposed Use Case
**Proposed Record Category:** *Land Record Extract Verification and Amendment History*

When citizens, banks, or courts rely on printed or PDF land record extracts, two recurring trust challenges arise:
1. **Tamper-Evidence:** Verifying that a presented extract was genuinely issued by the authorized revenue office and has not been altered after issuance.
2. **Amendment & Revocation Visibility:** Determining whether a historical extract has been superseded by a subsequent mutation, correction, or cancellation order.

**What Bharat Trust Log Does (and Does Not Do):**
- **Proves:** Cryptographic data integrity, issuing-key origin, inclusion in an append-only log, and linked version history (`ISSUED` → `AMENDED` / `REVOKED`).
- **Does NOT Prove:** Factual land ownership, title validity, or legal enforceability—nor does it replace any official statutory land-record system.

---

## 2. Proposed Scope & Out-of-Scope Items

### In Scope (Proposed Sandbox Pilot)
- Anchoring **synthetic** (and later, if approved, non-sensitive/authorized) land record extract metadata, canonical SHA-256 hashes, Ed25519 signatures, and QR codes.
- Linked version history (`ISSUED`, `AMENDED`, `REVOKED`) for extracts.
- Citizen QR / Record Number verification via a unified verification portal.
- Auditor monitoring of Witness checkpoints, signed receipts, and tamper/rollback alerts.

### Out of Scope
- Replacing official statutory land-record databases or mutation workflows.
- Storing unrestricted personal landowner PII on any shared or public ledger.
- Statewide rollout or production deployment without completing `SEC-01`–`SEC-06` and formal departmental/legal approvals.

---

## 3. Citizen, Issuing Officer & Auditor Workflows
- **Issuing Officer (Future Authenticated Role):** Issues a synthetic land extract via an authenticated portal or departmental adapter, generating a `BTL-...` record number, SHA-256 digest, Ed25519 signature, and QR code. Corrections are issued as linked `AMENDED` entries referencing `parent_record_number`.
- **Citizen / Bank / Verifier:** Scans the QR code or enters the Record Number on `/verify` to confirm cryptographic integrity, inclusion proof, and whether a newer `AMENDED` or `REVOKED` version exists.
- **Auditor:** Uses `/auditor` to verify System Health, Authority & Witness key fingerprints, signed Witness receipts, and full-log tamper/rollback alerts.

---

## 4. Record Lifecycle (`Issue → Verify → Amend → Revoke`)
1. **Issue (`ISSUED`, `v1`):** Original extract anchored with `previous_hash` and Merkle root.
2. **Verify:** `/verify` validates SHA-256, Ed25519 signature, chain link, and Merkle inclusion proof.
3. **Amend (`AMENDED`, `v2+`):** Linked new record references `parent_record_number`; verifying `v1` displays an amber **Version Notice** pointing to `v2`.
4. **Revoke (`REVOKED`):** Linked revocation entry marks the prior extract as superseded/revoked while preserving full audit history.

---

## 5. Proposed Pilot Participants & Responsibilities
- **Departmental Sponsor / Revenue Operations:** Defines synthetic/test extract schemas and validates officer UX.
- **Departmental IT / Security Team:** Reviews `SECURITY_GAP_REGISTER.md`, configures officer authentication (`SEC-01`), and provisions isolated Authority infrastructure.
- **Independent Witness Host (Audit / State Data Center / Academic Partner):** Operates the separate Witness service and database (`SEC-02`).

---

## 6. Synthetic-Data Demonstration Plan
Before any real-data consideration, conduct a two-stage synthetic demonstration:
1. Local prototype walkthrough using existing synthetic records (including `Land Record` entries).
2. Two-VM PostgreSQL + HTTPS sandbox using synthetic parcel/taluka extracts (e.g., `Pune-Demo-Taluka`, `Plot-402-B-Synthetic`) to test issuance, amendments, QR verification, and Witness offline/recovery resilience.

---

## 7. Success Criteria & Measurable KPIs
- **100%** of synthetic issued, amended, and revoked extracts verifiable via QR and Record Number.
- **100%** of simulated field tampering, record deletion, and tail-truncation rollbacks detected by the Auditor scanner + Witness.
- **0** lost checkpoints during simulated Witness downtime (ordered recovery via `witness_delivery_queue`).
- **0** real citizen PII fields exposed on public verification endpoints.

---

## 8. Risks, Limitations & Mitigations
- **Risk:** Verifiers mistaking cryptographic validity for legal title ownership → **Mitigation:** Prominent `Scope of Verification` disclaimer on every verification result.
- **Risk:** Unauthorized issuance without officer login (`SEC-01`) → **Mitigation:** Officer SSO/mTLS is a hard prerequisite before any departmental sandbox.
- **Risk:** Same-host Witness compromise (`SEC-02`) → **Mitigation:** Require separate administrative/host deployment for Witness in Stage C/D.

---

## 9. Pilot Prerequisites & Go/No-Go Conditions
- **Current Verdict:** **GO** for supervised local synthetic-data demonstration; **NO-GO** for production or real land-record data.
- **Sandbox Pilot Prerequisites:** Officer authentication (`SEC-01`), separate Witness host (`SEC-02`), PostgreSQL + KMS/HSM (`SEC-05`), Redis nonce store (`SEC-04`), and formal departmental + legal/privacy sign-off.
