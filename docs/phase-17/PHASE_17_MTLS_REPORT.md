# Phase 17 — Mutual TLS (mTLS) Authentication Report (`SEC-06`)

**Project:** Bharat Trust Log  
**Sprint:** Security Remediation Sprint 5 — Mutual TLS (`SEC-06`)  
**Date:** 2026-12-18  
**SEC-06 Status:** **mTLS Foundation Implemented & Locally Tested; Two-Host PKI Deployment Still OPEN**

---

## 1. Files Changed & Created
- [mtls.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/mtls.py) — Implemented `build_authority_ssl_context()`, `build_witness_ssl_context()`, `create_witness_httpx_client()` (with optional `WITNESS_TLS_EXPECTED_IDENTITY` peer cert SAN/CN verification), `verify_pem_certificate()`, and `verify_proxy_forwarded_mtls_headers()` (authenticated via constant-time `X-BTL-Proxy-Secret`).
- [config.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/core/config.py) — Added `WITNESS_MTLS_ENABLED`, `AUTHORITY_TLS_CERT_PATH`, `AUTHORITY_TLS_KEY_PATH`, `AUTHORITY_TLS_KEY_PASSWORD`, `WITNESS_TLS_EXPECTED_IDENTITY`, and `get_witness_ssl_context()` (fails closed in `production` or when mTLS is enabled; never returns `False`).
- [retry_queue.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/retry_queue.py), [audit.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/audit.py), [demo.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/demo.py) — Routed all Authority-to-Witness `httpx` clients through `create_witness_httpx_client()`.
- [witness/app.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/witness/app.py) — Added `_verify_witness_mtls()` inside `require_service_auth()` supporting direct TLS peer certificates and authenticated reverse-proxy mTLS headers, layered on top of HMAC-SHA256 + persistent nonce checks.
- [Caddyfile.witness](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/Caddyfile.witness) — Configured Caddy `client_auth` (`require_and_verify` against `internal-ca.crt`) and authenticated proxy headers.
- [test_mtls.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/tests/test_mtls.py) — Added isolated mTLS handshake, certificate validation, identity pinning, and proxy/HMAC/nonce tests.

---

## 2. Certificate Lifecycle & Security Controls
- **Key Separation:** TLS certificates and private keys (`AUTHORITY_TLS_KEY_PATH`, Witness server key) are strictly separate from Ed25519 log/checkpoint/receipt signing keys.
- **Provisioning & Renewal:** Internal PKI issues separate leaf certificates for Authority (`authority.example.gov.in`) and Witness (`witness.example.gov.in`) signed by a shared internal CA (`WITNESS_TLS_CA_BUNDLE` / `internal-ca.crt`). Rotate leaf certificates before `notAfter` expiry (automated ACME/internal step-ca or scheduled rollover with dual-CA bundle overlap during CA rotation).
- **Expiration & Revocation:** Python `ssl.CERT_REQUIRED` and `verify_pem_certificate()` reject expired certificates; for emergency revocation prior to expiry, remove/replace the compromised leaf or rotate the trusted CA bundle and `WITNESS_PROXY_SHARED_SECRET`.
- **Reverse-Proxy Header Safety:** Witness never trusts arbitrary client-supplied `X-BTL-Client-Cert-*` headers. Forwarded proxy headers are accepted only when `WITNESS_TRUST_PROXY_MTLS_HEADERS=true` AND `X-BTL-Proxy-Secret` matches `WITNESS_PROXY_SHARED_SECRET` in constant time.

---

## 3. Honest Status Distinction
- **mTLS Configuration & Identity Validation Implemented:** Authority client cert presentation, Witness server identity pinning, and Witness client cert / authenticated proxy validation implemented.
- **Local Certificate-Based Tests:** Isolated `tests/test_mtls.py` tests real TLS 1.2+ mutual authentication handshakes, missing/untrusted/expired client cert rejection, wrong server identity rejection, spoofed proxy header rejection, and HMAC/persistent-nonce/receipt verification.
- **Two-Host / Production PKI Deployment:** Not deployed or tested across two physical/cloud hosts (`docker` and `psql` are not installed locally).
- **Independent Security Audit:** Not performed; production **NO-GO** remains unchanged.