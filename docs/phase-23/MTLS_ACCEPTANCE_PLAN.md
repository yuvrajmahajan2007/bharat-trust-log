# Two-Host mTLS Acceptance Test Plan

**Date:** 2026-12-18  
**Status:** Local `ssl.SSLContext` & Proxy Tests Passed; Two-Host Acceptance **OPEN**

1. **Provision Two Separate Hosts:** Host A (Authority) and Host B (Witness + Caddy `deploy/Caddyfile.witness`).
2. **PKI & Certs:** Issue separate `authority` and `witness` leaf certificates from the internal CA (never reusing Ed25519 signing keys).
3. **Required Pass Criteria:**
   - Authority -> Witness `GET /witness/status` & `POST /witness/checkpoints` succeed (`200`/`201`) with valid mTLS + `WITNESS_TLS_EXPECTED_IDENTITY` + HMAC + `X-BTL-Proxy-Secret`.
   - Requests without a client cert, with an untrusted CA cert, or with an expired cert are rejected at TLS handshake.
   - Direct requests spoofing `X-BTL-Client-Cert-*` without `X-BTL-Proxy-Secret` are rejected (`403`).
   - Cert renewal & CA rotation succeed with zero downtime using overlapping CA bundle.
