# Two-Host mTLS Validation Report — Phase 22

**Date:** 2026-12-18  
**Two-Host Deployment Status:** **OPEN** (Single Windows workstation; no second host or Docker daemon)

## 1. Local Isolated mTLS & Proxy Boundary Tests (`PASSED`)
- `test_production_mtls_fails_closed_when_missing` (`PASSED`)
- `test_mtls_handshake_accepts_valid_authority_and_witness_certs` (`PASSED`)
- `test_mtls_rejects_missing_untrusted_expired_and_wrong_identity` (`PASSED` — missing cert, untrusted CA, expired cert, wrong `WITNESS_TLS_EXPECTED_IDENTITY`)
- `test_witness_proxy_mtls_and_hmac_nonce_enforcement` (`PASSED` — spoofed proxy header without `X-BTL-Proxy-Secret` rejected `403`, wrong client identity rejected `403`, invalid HMAC rejected `401`, valid mTLS+HMAC accepted `201`, replayed nonce rejected `401`)

## 2. Remaining Two-Host Requirements
Deploy `deploy/docker-compose.authority.yml` on Host A and `deploy/docker-compose.witness.yml` + `deploy/Caddyfile.witness` on Host B with separate internal PKI certificates, firewall allowlists (`443/tcp` only), and run `deploy/validate_two_host.py`.
