# Phase 23 — Infrastructure Acquisition & External Validation Plan

**Date:** 2026-12-18  
**Verdict:** **GO** for supervised local synthetic-data demo; **NO-GO** for production or real government data.

## 1. Capability Separation
- **Locally Tested (SQLite & In-Process TLS):** Auth/RBAC (`SEC-01`), RFC 9162 proofs & `WitnessCheckpointRfc9162` persistence (`SEC-03`), persistent nonce (`SEC-04`), Alembic `0001`/`0002` & `LocalDevKeyProvider` rotation (`SEC-05`), local `ssl.SSLContext` mTLS & proxy secret validation (`SEC-06`).
- **Externally Tested:** **None** (no external PostgreSQL 16, second host, PKI, or KMS/HSM provisioned).
- **Unverified Capabilities:** Live PostgreSQL 16 concurrency & `pg_dump`/`pg_restore`, two-host Caddy mTLS, external KMS/HSM signing, departmental SSO/OIDC, and independent security audit.

## 2. Prioritized Infrastructure Acquisition Checklist
1. **P1 — PostgreSQL 16 & Docker (`>= 25 GB` disk + Admin UAC + reboot):** Acceptance = `test_postgresql_live_migration_and_write` passes (`0` skipped) + `pg_dump`/`pg_restore` verified.
2. **P2 — Two Separate Hosts + Internal PKI:** Acceptance = Host A & Host B pass `MTLS_ACCEPTANCE_PLAN.md` over `443/tcp`.
3. **P3 — External KMS/HSM:** Acceptance = Real `KeyProvider` adapter signs/rotates without local private keys.
4. **P4 — Departmental SSO/OIDC + Independent Security Audit:** Acceptance = Zero high/critical unresolved findings.
