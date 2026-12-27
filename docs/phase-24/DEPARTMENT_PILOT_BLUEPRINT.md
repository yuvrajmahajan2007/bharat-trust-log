# Department Pilot Blueprint — Maharashtra Revenue & Land Records (Proposed)

**Date:** 2026-12-18  
**Status:** Proposed Synthetic-Data Pilot Blueprint Only (No Official Approval, Endorsement, or Government Integration)  
**Cross-References:** `docs/phase-11/MAHARASHTRA_LAND_RECORDS_PILOT_PROPOSAL.md`, `docs/MULTI_DEPARTMENT_VISION.md`, `docs/phase-19/SECURITY_EVIDENCE_MATRIX.md`

## 1. Scope & Disclaimers
- **Proposed Department & Use Case:** Maharashtra Revenue & Land Records — *Land Record Extract Verification & Amendment History* (synthetic data only).
- **Legal & Factual Boundary:** Cryptographic verification proves record integrity, issuing-key signature, and append-only amendment history since anchoring. It does **not** verify legal land ownership, mutation validity, or replace official departmental land-record systems.

## 2. Department-Specific Schema, Roles & Workflows
- **Synthetic Record Schema (`category = "Land Record Extract"`):** `record_number`, `department = "Maharashtra Revenue & Land Records (Synthetic)"`, `title`, `issued_by`, `summary`, `metadata` (`synthetic: true`, `district_code`, `taluka_code`, `survey_number_synthetic`, `extract_type`, `mutation_ref_synthetic`), `previous_hash`, `document_hash`, `signature_hex`, `record_action` (`ISSUED` | `AMENDED` | `REVOKED`), `version`, `parent_record_number`.
- **Roles (`SEC-01`):** `ISSUING_OFFICER` (issue/amend/revoke within own department), `DEPARTMENT_ADMIN` (manage departmental users), `AUDITOR` (verify & inspect audit/checkpoint/RFC 9162 consistency), Public Citizen (read-only QR/record verification).
- **Privacy & Data Minimization:** Anchor canonical hashes and minimal non-sensitive synthetic metadata only; avoid storing sensitive PII/Aadhaar/bank details in public transparency logs.
- **Tenant & Key Isolation (`SEC-05`, `SEC-01`):** Dedicated departmental tenant DB/schema and dedicated Authority signing key (`KeyProvider` `key_id`) isolated from other departments and from the independent Witness key.
