# Prioritized External Validation Action Plan

**Date:** 2026-12-18

| Priority | Gap ID | Target Validation | Acceptance Criteria |
| --- | --- | --- | --- |
| **P1** | `SEC-05`, `SEC-04` | **PostgreSQL 16:** Provision isolated Authority & Witness PG 16 instances; run Alembic `0001`+`0002` and `deploy/run_reproducible_validation.py`. | `test_postgresql_live_migration_and_write` passes (`0` skipped), concurrent nonce uniqueness & `pg_dump`/`pg_restore` verified. |
| **P2** | `SEC-02`, `SEC-06` | **Two-Host HTTPS/mTLS:** Deploy Authority (Host A) & Witness + Caddy (Host B) with internal PKI certs and firewall rules (`443/tcp`). | `MTLS_ACCEPTANCE_PLAN.md` passes; missing/expired/untrusted certs rejected at TLS handshake; spoofed proxy headers rejected (`403`). |
| **P3** | `SEC-05` | **External KMS/HSM:** Wire `ExternalKmsHsmAdapter` to a real PKCS#11 HSM or cloud KMS with separate Authority/Witness keys. | Signing, key rotation, and historical verification succeed with zero local private keys. |
| **P4** | `SEC-01` | **Departmental SSO/OIDC:** Integrate government-approved OIDC/SAML IdP mapping verified department & role claims. | MFA-backed officer login replaces local demo credentials in sandbox. |
| **P5** | `SEC-03`, All | **Independent Security Audit:** Engage external cryptography & application security reviewers using `INDEPENDENT_AUDIT_SCOPE.md`. | Zero unresolved high/critical findings prior to any pilot sign-off. |
