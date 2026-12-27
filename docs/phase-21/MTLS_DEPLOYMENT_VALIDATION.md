# mTLS Deployment Validation Report — Phase 21

**Date:** 2026-12-18  
**Status:** **Isolated Local TLS/mTLS Tests Passed; Multi-Container / Two-Host Deployment OPEN**

## 1. Disposable Certificate & mTLS Validation Executed
- Tested [generate_test_mtls_certs.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/generate_test_mtls_certs.py) in a temporary directory (`%TEMP%`), generating `ca.crt`, `authority.crt`, `authority.key`, `witness.crt`, `witness.key` (separate from Ed25519 signing keys) and removing the temp directory afterward.
- Executed `pytest tests/test_mtls.py tests/test_two_host_https.py -v`: **9 passed**:
  - `test_mtls_handshake_accepts_valid_authority_and_witness_certs` (`PASSED`)
  - `test_mtls_rejects_missing_untrusted_expired_and_wrong_identity` (`PASSED`)
  - `test_witness_proxy_mtls_and_hmac_nonce_enforcement` (`PASSED`)
  - `test_production_mtls_fails_closed_when_missing` (`PASSED`)
  - Plus all 5 HTTPS/TLS certificate tests (`PASSED`).

## 2. Not Yet Executed
- Live Caddy `client_auth` (`deploy/Caddyfile.witness`) termination across two separate containers or physical hosts (requires Docker / two hosts).
