# Department Stakeholder Discovery Guide

> **Notice:** No official contacts, names, emails, or commitments are assumed or invented. This guide is for structured discovery meetings with prospective departmental stakeholders.

---

## 1. General Discovery Questions for Department Officials
1. What are the department's top pain points around third-party verification of issued extracts (e.g., banks, courts, citizens)?
2. Which verification requests currently require manual office confirmation?
3. What would make a non-invasive, additive verification layer useful without disrupting existing portals?

## 2. Current Issuance & Amendment Workflow Questions
1. How are land-record extracts currently issued, signed, and delivered to citizens?
2. When a mutation, clerical correction, or court-ordered stay/cancellation occurs, how is the prior extract marked or superseded?
3. Do citizens or verifiers currently have a way to check whether a printed/PDF extract is still the latest version?

## 3. Authoritative Source System Questions (No System Assumptions)
1. Which internal application/database serves as the authoritative source of record for extracts?
2. Can that system emit an asynchronous webhook or outbox event when an extract is issued, amended, or revoked?
3. What archival and retention rules apply to historical versions and audit logs?

## 4. Identity, Signing Authority & Audit Responsibility Questions
1. Which identity provider (SSO / OIDC / e-Pramaan / PKI / mTLS) authenticates issuing officers?
2. Who is authorized to sign or approve amendments and revocations (role hierarchy)?
3. Which internal audit unit or external partner would be appropriate to host an independent Witness node?

## 5. Data Classification & Privacy Questions
1. Which fields on an extract are public/verifiable reference metadata versus restricted personal data?
2. Can verification succeed using only canonical hashes, record numbers, and minimal non-PII metadata?
3. What statutory privacy and data-minimization rules govern public verification portals?

## 6. IT & Security Approval Requirements
1. What infrastructure (VM, PostgreSQL, TLS, KMS/HSM) and network/firewall approvals are required for a two-host sandbox?
2. What security testing (VAPT, CERT-In empanelled audit, source review) is mandatory before any non-synthetic pilot?

## 7. Identifying a Suitable Pilot Record Category
- **Selection Criteria:** High third-party verification demand, clear amendment/revocation lifecycle, low/no sensitive PII exposure in public metadata, and willingness of one office/taluka to test in a sandbox.

## 8. Meeting Outcomes to Document
- Confirmed (or declined) interest in a Stage 1 synthetic-data sandbox.
- Agreed candidate extract type and non-PII metadata fields.
- Identified IT security, identity, and Witness-hosting leads.
- Recorded blockers and next review date.
