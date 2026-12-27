# Department Integration Framework (Proposed Architecture)

> **Scope Notice:** This is a **future integration design**. The current prototype exposes an unauthenticated REST API (`POST /api/v1/records`) and does not yet implement tenant isolation, schema registries, or departmental connectors.

---

## A. Current Prototype Interface
- Single REST endpoint `POST /api/v1/records` accepting `{title, department, category, issued_by, recipient_name, summary, metadata, record_action, parent_record_number}`.
- Single `authority_log_state` and single Ed25519 signing key.

---

## B. Proposed Departmental Integration Architecture

### 1. Department-Specific Record Schemas
Each onboarded department registers a versioned JSON Schema (e.g., `revenue.land_mutation.v1`, `education.degree.v1`, `transport.permit.v1`, `health.licence.v1`, `food.fps_licence.v1`, `home.pcc.v1`, `works.tender_award.v1`).
- **Canonicalization:** Only schema-validated fields are canonically serialized and SHA-256 hashed.
- **Privacy by Design:** Sensitive personal identifiers (e.g., full address, Aadhaar/PAN) stay inside the department's own restricted system and are **never** written to the transparency log; only salted/blinded commitments or minimal public reference metadata are anchored.

### 2. Configurable Integration Adapters
Existing departmental systems integrate without replacing legacy databases:
- **REST API / mTLS Gateway:** Legacy apps push issuance/amendment/revocation events to their isolated department log service.
- **Batch / Async Outbox Adapter:** High-volume departments (e.g., Municipal, Transport) emit signed outbox events to a department-scoped queue.
- **Unified QR & Verification Link:** Every adapter returns a standard QR code and `/verify?tenant=<dept>&record=<id>` URL for the **Common Verification Interface**.

### 3. Append-Only Amendment & Revocation Lifecycle
- All departments follow a uniform lifecycle: `ISSUED` → `AMENDED` (linked `parent_record_number`, `version + 1`) or `REVOKED`.
- Cross-department verification (e.g., Public Works verifying a Municipal trade licence) queries the common verification gateway using an explicit inter-department authorization token and receives only cryptographic validity + current version status (`ISSUED` / `AMENDED` / `REVOKED`), **not** raw departmental PII.

---

## C. Requirements for Future Government-Approved Pilots
- Schema governance approved by the participating department's domain owner.
- Authenticated API gateway (OIDC/OAuth2 + mTLS) per department (`SEC-01`).
- Explicit data-sharing memorandums and policy rules before enabling any cross-department verification.
