# Project Capability and Limitations — Phase 26

**Date:** 2026-12-18

## 1. Verified Local Capabilities
- Append-only SHA-256 + Ed25519 record commitments, QR verification, linked `AMENDED`/`REVOKED` versions, and superseded-version notices.
- Full-log integrity scanner (`HASH_TAMPERING_DETECTED`, `CHAIN_LINK_MISMATCH`, `SEQUENCE_GAP_OR_REORDER`, `INVALID_ED25519_SIGNATURE`).
- Independent Witness service with separate DB/key, rollback/fork rejection, signed receipts, persistent retry queue, persistent DB nonces (`SEC-04`), RFC 9162 consistency proofs & `WitnessCheckpointRfc9162` persistence (`SEC-03`), local `scrypt` RBAC (`SEC-01`), and local `ssl.SSLContext` mTLS (`SEC-06`).

## 2. Current Security & Infrastructure Limitations (Open `SEC-01` – `SEC-06`)
- **Same-Machine Demo:** Authority (`8000`) and Witness (`8001`) run on `127.0.0.1` SQLite databases (not administratively or geographically independent).
- **No Live PostgreSQL 16 (`SEC-05`):** PostgreSQL 16 is not installed locally (`test_postgresql_live_migration_and_write` skipped).
- **No External KMS/HSM (`SEC-05`):** Local dev JSON keystores are used; `ExternalKmsHsmAdapter` is a fail-closed stub.
- **No Departmental SSO/OIDC (`SEC-01`):** Local accounts only; no government IdP integration.
- **No Independent Security Audit (`SEC-03`):** Cryptographic and infrastructure review has not been performed by an external auditor.

## 3. Required Departmental Participation for Any Future Sandbox Pilot
Formal departmental sponsorship, legal/privacy classification review, synthetic-to-sandbox test data governance, departmental IdP/PKI coordination, and security review sign-off.
