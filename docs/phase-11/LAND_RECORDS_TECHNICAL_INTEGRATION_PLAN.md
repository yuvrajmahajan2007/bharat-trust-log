# Land Records Technical Integration Plan (Proposed Architecture)

> **Important Notice:** This is a **proposed technical architecture** for a future sandbox pilot. It does **not** claim integration with any official Maharashtra government system, nor does it describe any existing government API endpoints. All schemas below use synthetic demonstration data only.

---

## 1. Proposed Integration Architecture
Bharat Trust Log operates as an **additive, non-invasive transparency layer** alongside existing departmental systems:
1. The departmental system remains the authoritative system of record.
2. On extract issuance, amendment, or revocation, an authenticated integration adapter submits a **minimized canonical payload** (never unrestricted PII) to the department's isolated Authority Log service.
3. The Authority computes SHA-256, signs with its Ed25519 key, anchors into its Merkle Tree, returns a `BTL-...` ID + QR code, and queues a signed checkpoint for the remote Independent Witness.

---

## 2. Department System Integration Options
- **Option A — Authenticated REST/mTLS Webhook (Real-Time):** Departmental application calls the isolated Authority API (`POST /api/v1/records`) upon extract generation.
- **Option B — Outbox / Batch Sync Adapter (Asynchronous):** Departmental system writes signed extract events to an internal outbox table; a local connector forwards them to the Authority node without modifying legacy application code.
- **Option C — Standalone Officer Portal (Sandbox Phase):** Officers use the authenticated `/department` web UI for synthetic-data evaluation.

---

## 3. Versioned JSON Record Schema Example (Synthetic Data Only)
Proposed schema `revenue.land_extract.v1` (illustrative, not implemented in current prototype):

```json
{
  "schema_version": "revenue.land_extract.v1",
  "title": "Synthetic Land Extract — Plot 402/B",
  "department": "Revenue & Land Records (Demo Tenant)",
  "category": "Land Record",
  "issued_by": "Taluka Revenue Office (Demo)",
  "record_action": "ISSUED",
  "parent_record_number": null,
  "summary": "Synthetic land extract issued for integrity verification demonstration.",
  "metadata": {
    "demo_district": "Pune-Demo",
    "demo_taluka": "Haveli-Demo",
    "demo_survey_no": "402/B-SYNTHETIC",
    "extract_type": "Synthetic-Extract-Demo",
    "area_hectares": "1.45"
  }
}
```

---

## 4. Hash Commitment, Digital Signature & QR Verification Workflow
1. **Canonicalization & SHA-256:** Deterministic JSON serialization (`sort_keys=True`) of record fields + `log_index` + `previous_hash` + `version` + `record_action` + `parent_record_number` produces `document_hash`.
2. **Ed25519 Signature:** Department Authority signs `document_hash` using its KMS/HSM-backed Ed25519 private key.
3. **QR Generation:** PNG QR code encodes `https://<verify-domain>/verify?record=<record_number>&hash=<document_hash>`.
4. **Citizen Verification:** `/verify` recomputes/checks `document_hash`, verifies Ed25519 signature, verifies Merkle inclusion proof, checks `previous_hash` linkage, and checks for newer `AMENDED` / `REVOKED` entries.

---

## 5. Amendment & Revocation Handling
- **Amendment:** New record with `record_action="AMENDED"`, `parent_record_number="<original>"`, `version=N+1`. Original record stays immutable.
- **Revocation:** New record with `record_action="REVOKED"`, `parent_record_number="<original>"`. Verifying the original record surfaces an amber **Version Notice** linking to the revocation entry.

---

## 6. Tenant Isolation, Access Control & Witness Requirements
- **Tenant Isolation:** Dedicated PostgreSQL database/instance for the Revenue & Land Records tenant (`SEC-05`); no shared unrestricted PII database with other departments.
- **Access Control:** OIDC/SSO + mTLS officer authentication (`SEC-01`) with RBAC (`Issuing Officer`, `Department Admin`, `Auditor`).
- **Witness & Checkpoints:** Separate Witness VM/database over HTTPS (`WITNESS_BASE_URL=https://...`), mutual TLS + HMAC-SHA256 + Redis nonce store (`SEC-04`), and Witness-signed acceptance receipts.
- **Key Management & Audit:** Separate Ed25519 keypairs for Authority and Witness, stored in KMS/HSM with documented key rotation and public Key Registry.

---

## 7. Privacy & Data Minimization
- Anchor only hashes and minimal non-sensitive reference metadata; keep sensitive citizen/landowner PII inside the department's restricted system.
- Include explicit UI and API disclaimers that cryptographic verification proves **integrity and history, not legal title or ownership**.
