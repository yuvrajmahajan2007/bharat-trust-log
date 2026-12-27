# First Meeting Presentation Guide (11-Slide Concise Structure)

> **Status:** Independently developed prototype. **GO** for supervised local synthetic demo; **NO-GO** for production or real data.

---

### Slide 1 — Title & Honest Scope
- **Content:** Bharat Trust Log — Proposed Land Record Extract Verification & Amendment History Concept; independent prototype; synthetic data only; not officially approved or integrated.

### Slide 2 — Department-Specific Problem Statement
- **Content:** Challenges verifying printed/PDF land extracts externally; difficulty for citizens/banks to know if an extract was amended or revoked after issuance; single-server trust limits.

### Slide 3 — What Bharat Trust Log Does (and Does Not Do)
- **Content:** Proves **cryptographic integrity, issuing-key origin, and version history**; does **not** prove factual ownership or legal title, and does **not** replace official land-record systems.

### Slide 4 — Live Prototype Demonstration (Part 1: Issue & QR Verify)
- **Content:** Live walkthrough on `/department` and `/verify` using synthetic land-record extract (`SHA-256`, `Ed25519`, `Merkle Tree`, PNG QR code).

### Slide 5 — Live Prototype Demonstration (Part 2: Amendment & History)
- **Content:** Issuing a linked `AMENDED` record; verifying the original record shows the amber `Version Notice`; inspecting `/history`.

### Slide 6 — Live Prototype Demonstration (Part 3: Auditor & Witness)
- **Content:** `/auditor` System Health, Authority & Witness key fingerprints, `RECEIPT VERIFIED`, tamper detection, and Witness offline retry queue recovery.

### Slide 7 — Proposed Future Architecture (Additive Integration)
- **Content:** Official system remains authoritative; authenticated adapter anchors minimized non-PII hashes into an isolated department Authority node + remote Independent Witness (`LAND_RECORDS_TECHNICAL_INTEGRATION_PLAN.md`).

### Slide 8 — Current Security Limitations (Transparent Disclosure)
- **Content:** `SEC-01` (no officer auth yet), `SEC-02` (local same-host Witness in demo), `SEC-03` (prefix consistency proofs, not RFC 9162 `SUBPROOF`), `SEC-04` (in-memory nonce cache), `SEC-05` (SQLite/dev keys in local demo).

### Slide 9 — Proposed Synthetic-Data Sandbox Pilot (Phase B/D)
- **Content:** Two-VM PostgreSQL + HTTPS sandbox with synthetic data first; officer auth + KMS/HSM (`SEC-01`–`SEC-06`) mandatory before any authenticated departmental sandbox.

### Slide 10 — Phased Roadmap & Exit/Rollback Plan
- **Content:** Phases A–E (`LAND_RECORDS_PILOT_ROADMAP.md`); additive design allows instant halt without impacting legacy systems.

### Slide 11 — Discussion Questions
- **Content:** Candidate synthetic extract fields, departmental identity provider (SSO/OIDC/mTLS), potential Witness host, and security review process.
