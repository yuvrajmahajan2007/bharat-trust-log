# Stakeholder Meeting Guide — Bharat Trust Log

> **Purpose:** Structured guide for technical and administrative discussions with department officials evaluating the Bharat Trust Log prototype.

---

## 1. Suggested Meeting Agenda (45 Minutes)
1. **Opening & Prototype Scope (5 min):** State clearly that this is an independent prototype using synthetic data only (**GO** for local demo; **NO-GO** for production/real data).
2. **Problem & Architecture Briefing (10 min):** Walk through `GOVERNMENT_PRESENTATION_FINAL.md` Slides 2–5.
3. **Live Demonstration (15 min):** Issuance + QR, Citizen Verification, Linked Amendment, Auditor Dashboard, and Witness Receipt (`GOVERNMENT_LIVE_DEMO_GUIDE.md`).
4. **Security Gaps & Multi-Department Vision (10 min):** Review `SECURITY_GAP_REGISTER.md` (`SEC-01`–`SEC-06`) and `MULTI_DEPARTMENT_VISION.md`.
5. **Q&A & Pilot Scoping Discussion (5 min):** Identify next-step questions and candidate sandbox scope.

## 2. Questions to Ask Department Officials
1. Which existing record workflows experience the highest verification friction or dispute rates (e.g., certificates, licences, tender awards, RTI replies, land extracts)?
2. Are corrections or revocations currently tracked as linked immutable versions, or overwritten in place?
3. What identity provider (SSO / OIDC / e-Pramaan / mTLS) does your department use for officer authentication?
4. Which non-sensitive, non-PII record category would be safest for a Stage 1 synthetic or public-order sandbox?
5. Which independent audit unit, state data center, or academic partner could operate a separate Witness node?
6. What statutory retention, privacy, and CERT-In / security audit approvals are required before any real-data consideration?

## 3. Identifying a Suitable Pilot Department & Record Category
- **Best Initial Candidates:** Public Works (tender awards / work orders), Education (synthetic/test academic credentials), or RTI replies—where records are naturally public or easily tested without sensitive PII.
- **Avoid Initially:** High-sensitivity PII registries (e.g., Home/Police or Health patient records) until `SEC-01`–`SEC-06` and legal/privacy reviews are completed.

## 4. Stakeholder Roles & Expected Decisions
- **Departmental Head / Sponsor:** Decide whether to authorize a non-binding, synthetic-data Stage 1 sandbox evaluation.
- **Departmental IT / Security Lead:** Review `SECURITY_GAP_REGISTER.md` and specify officer auth + KMS + PostgreSQL hosting requirements.
- **Audit / Oversight Representative:** Evaluate Witness node hosting and audit alert workflows.

## 5. Follow-Up Actions
- Share `GOVERNMENT_CONCEPT_NOTE.md`, `ACCEPTANCE_TEST_REPORT.md`, and `SECURITY_GAP_REGISTER.md` with attendees.
- Document any candidate department/record category and security prerequisites agreed upon.
- Schedule a technical architecture deep-dive if a Stage 1 two-VM synthetic sandbox is approved.
