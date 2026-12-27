# Integration Boundary Specification — Phase 24

**Date:** 2026-12-18  
**Status:** Architecture Specification Only (Zero Connections to Government Systems)

## 1. Departmental Integration Boundary
- **Authoritative Source Boundary:** Existing departmental land-record systems remain the sole system of record. Bharat Trust Log operates as a **downstream, append-only verification & provenance layer** receiving explicitly exported synthetic/approved extract commitments.
- **Inbound Boundary:** Authenticated departmental adapter (`OIDC/SSO` + RBAC + tenant check; future `SEC-01`) submits canonical record payloads to Authority `POST /api/v1/records`.
- **Outbound Citizen Boundary:** Public `POST /api/v1/verify`, `GET /api/v1/audit/summary`, and `GET /api/v1/audit/consistency` return cryptographic verification status, superseded-version notices, and `INTEGRITY_DISCLAIMER` without exposing private keys or internal credentials.
- **Authority-to-Witness Boundary (`SEC-02`, `SEC-06`):** Separate host/network boundary protected by HTTPS + mTLS (`Caddyfile.witness` + `X-BTL-Proxy-Secret`), HMAC-SHA256, `WitnessUsedNonce` replay protection (`SEC-04`), and `WitnessCheckpointRfc9162` root pinning (`SEC-03`).
