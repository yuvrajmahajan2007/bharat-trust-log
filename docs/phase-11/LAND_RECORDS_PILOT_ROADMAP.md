# Land Records Pilot Roadmap (Phased Strategy)

> **Important Notice:** This roadmap is a **proposed planning framework** using no invented timelines or budgets. Moving from one phase to the next requires explicit departmental, security, and legal sign-off.

---

## Phase A — Stakeholder Discovery
- **Activities:** Present the local synthetic prototype; conduct discovery interviews (`DEPARTMENT_STAKEHOLDER_DISCOVERY.md`); identify candidate extract type and Witness host.
- **Dependencies:** Availability of departmental operations, IT, and audit representatives.
- **Deliverables:** Discovery summary, agreed candidate synthetic extract schema, identified Witness host candidate.
- **Risks:** Misalignment on what cryptography proves → *Mitigation:* Clarify integrity vs. legal ownership upfront.
- **Exit Criteria:** Written agreement to evaluate a synthetic-data two-host proof of concept.

## Phase B — Synthetic-Data Proof of Concept
- **Activities:** Deploy Authority and Witness on two separate sandbox VMs with PostgreSQL 16 and HTTPS; seed synthetic land-record extracts; rehearse issuance, amendments, QR verification, and Witness offline recovery.
- **Dependencies:** Two isolated VMs, TLS certificates, PostgreSQL instances.
- **Deliverables:** Working two-host synthetic sandbox, test report confirming rollback & tamper detection.
- **Risks:** Using real data prematurely → *Mitigation:* Enforce synthetic-only test data policy.
- **Exit Criteria:** 100% pass on synthetic end-to-end and Witness resilience tests.

## Phase C — Security & Architecture Readiness
- **Activities:** Implement officer authentication/RBAC (`SEC-01`), KMS/HSM key custody (`SEC-05`), Redis nonce store (`SEC-04`), mTLS (`SEC-06`), and key rotation registry; conduct independent security & privacy review.
- **Dependencies:** Departmental identity provider (SSO/OIDC) and KMS/HSM specifications.
- **Deliverables:** Hardened build, updated `SECURITY_GAP_REGISTER.md`, security & privacy sign-off.
- **Risks:** Unresolved `SEC-01` or `SEC-02` blockers → *Mitigation:* Hard NO-GO gate until resolved.
- **Exit Criteria:** Formal IT security and legal/privacy clearance for a controlled sandbox pilot.

## Phase D — Controlled Departmental Sandbox Pilot
- **Activities:** Limited-scope, non-production sandbox alongside existing workflows with authorized departmental officers and an independent Witness node; monitor KPIs (`MAHARASHTRA_LAND_RECORDS_PILOT_PROPOSAL.md`).
- **Dependencies:** Phase C sign-off and operator training.
- **Deliverables:** Pilot telemetry report, auditor verification logs, officer usability feedback.
- **Risks:** Operational friction → *Mitigation:* Additive async/outbox adapter; exit/rollback plan preserves legacy systems.
- **Exit Criteria:** KPI targets met with zero unresolved integrity or privacy incidents.

## Phase E — Evaluation & Expansion Decision
- **Activities:** Joint review by Revenue & Land Records leadership, IT security, and audit teams to decide whether to conclude, refine, or propose a broader multi-department federation (`MULTI_DEPARTMENT_VISION.md`).
- **Dependencies:** Phase D evaluation report.
- **Deliverables:** Formal Go/No-Go evaluation memo.
- **Risks:** Premature scaling → *Mitigation:* Require separate security & schema approval for each new department.
- **Exit Criteria:** Formal departmental decision recorded.
