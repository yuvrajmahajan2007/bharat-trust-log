# Multi-Tenant Security Model (Proposed Architecture)

> **Scope Notice:** This document defines the **proposed target security model** for multi-department deployments. The current prototype does **not** implement multi-tenancy, RBAC, KMS/HSM, or mTLS.

---

## A. Current Prototype Security Posture
- Separate Authority and Witness Ed25519 keypairs (stored in local dev files or env vars).
- HMAC-SHA256 + timestamp + in-memory nonce replay protection between Authority and Witness.
- HTTPS enforced for non-local production Witness URLs.
- Known gaps documented in `docs/SECURITY_GAP_REGISTER.md` (`SEC-01` through `SEC-06`).

---

## B. Proposed Multi-Tenant Security Controls

### 1. Strict Tenant & Data Isolation
- **No Single Shared PII Database:** Each department (`tenant_id`) uses a physically or logically isolated PostgreSQL database/instance with separate credentials.
- **Data Minimization:** The transparency log stores cryptographic hashes, Merkle roots, signatures, and minimal non-sensitive reference fields.

### 2. Separate Authority Identities & Key Rotation
- Each department has its own **Ed25519 Authority Keypair** stored in an **HSM / Cloud KMS** (never in shared files or frontend bundles).
- **Key Rotation:** A public Key Registry records `{tenant_id, key_id, public_key_hex, valid_from, valid_until, status}` so historical records remain verifiable with prior keys after rotation, while compromised keys can be revoked.

### 3. Role-Based Access Control (RBAC)
- **Issuing Officer:** Authenticated via departmental SSO/OIDC + MFA; authorized to issue/amend/revoke only within their assigned `tenant_id` and record categories.
- **Department Admin:** Manages department schemas and key-rotation requests (cannot alter historical records).
- **Auditor / Public Verifier:** Read-only access to Merkle roots, inclusion proofs, Witness receipts, and audit alerts.

### 4. Independent Witness Trust Domains
- Witness nodes operate in **separate administrative and network domains** from departmental Authorities.
- Witness-to-Authority transport uses **mutual TLS (mTLS)** plus signed checkpoints and Witness-signed acceptance receipts, with a **Redis/PostgreSQL nonce store** (`SEC-04`).
- Cross-department verification requests are **deny-by-default** and require explicit policy authorization + full audit logging.

---

## C. Requirements for Future Government-Approved Pilots
- Complete resolution of `SEC-01` through `SEC-06` in `docs/SECURITY_GAP_REGISTER.md`.
- Independent third-party security audit, penetration test, and CERT-In / departmental compliance sign-off prior to any real-data pilot.
