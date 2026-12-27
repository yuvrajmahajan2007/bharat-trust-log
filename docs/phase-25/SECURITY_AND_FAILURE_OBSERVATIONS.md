# Security & Failure Observations — Phase 25

**Date:** 2026-12-18

1. **Schema Field Observation During Simulation:** `VerifyResponse` exposes `superseded_by` (string or `null`) and `latest_version_action` rather than a boolean `superseded` key; clients/verifiers must check `superseded_by != null` (or `reason`) to detect superseded records.
2. **Open Security Findings (`SEC-01` – `SEC-06` Remain OPEN Externally):**
   - `SEC-01`: Local `scrypt` RBAC works; departmental SSO/OIDC not integrated.
   - `SEC-02` / `SEC-06`: Local `ssl.SSLContext` & proxy mTLS tested; two-host deployment & internal PKI not provisioned.
   - `SEC-03`: RFC 9162 consistency & `WitnessCheckpointRfc9162` tested locally; independent audit pending.
   - `SEC-04` / `SEC-05`: Tested on SQLite only; live PostgreSQL 16 concurrency & external KMS/HSM remain unverified.
