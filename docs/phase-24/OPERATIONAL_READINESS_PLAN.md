# Operational Readiness Plan — Phase 24

**Date:** 2026-12-18  
**Scope:** Supervised Synthetic-Data Pilot Operations (Not Production-Ready)

- **Officer Onboarding & Department Admin:** Department Admin provisions synthetic/pilot accounts (`ISSUING_OFFICER`, `AUDITOR`) scoped to the department tenant; future pilot requires departmental SSO/OIDC (`SEC-01`) + MFA.
- **Auditor Access:** Read-only access to `/auditor`, `/history`, `/api/v1/audit/summary`, and `/api/v1/audit/consistency`; cannot issue, amend, or administer users.
- **Incident Response & Key Compromise:** On suspected tampering (`COMPROMISED`) or key compromise, halt issuance, preserve forensic DB/Witness snapshots, revoke compromised `key_id`, rotate via `KeyProvider` (`SEC-05`), update Witness `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX`, and start a new `log_id` trust epoch.
- **Backup, Restore & Monitoring:** Automated off-host `pg_dump` (no private keys in DB backups), separate HSM M-of-N key backup, Witness `witness_delivery_queue` monitoring (`pending_queue_count`, `failed_queue_count`), and TLS cert expiry alerts.
- **Training & Acceptance:** Officers, admins, and auditors complete supervised rehearsal of issuance, amendment, revocation, and Witness outage recovery before sandbox pilot kickoff.
