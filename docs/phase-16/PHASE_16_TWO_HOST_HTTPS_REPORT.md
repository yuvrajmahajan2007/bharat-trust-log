# Phase 16 — Two-Host Authority/Witness Architecture & HTTPS Report (`SEC-02`)

**Project:** Bharat Trust Log  
**Sprint:** Security Remediation Sprint 4 — Two-Host Architecture & HTTPS (`SEC-02`)  
**Date:** 2026-12-18  
**SEC-02 Status:** **Architecture Prepared & Isolated Local TLS Tested; Two-Host / Container Deployment Still OPEN**

---

## 1. Files Changed & Created
- [config.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/core/config.py) — Added `WITNESS_TLS_CA_BUNDLE`, `get_httpx_verify()` (never returns `False`), and strict production `get_witness_base_url()` rejecting empty or `http://` URLs (no accidental localhost fallback).
- [retry_queue.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/retry_queue.py) & [audit.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/audit.py) — Wired `verify=settings.get_httpx_verify()` into `httpx.Client` calls.
- [witness/service.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/witness/service.py) — Enforced fail-closed `500` in `WITNESS_ENV=production` if `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` is unset.
- [docker-compose.authority.yml](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/docker-compose.authority.yml), [docker-compose.witness.yml](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/docker-compose.witness.yml), [Caddyfile.witness](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/Caddyfile.witness), [validate_two_host.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/validate_two_host.py) — Separate two-host deployment templates & pre-flight validator.
- [test_two_host_https.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/tests/test_two_host_https.py) — Added 5 isolated TLS/HTTPS & fail-closed configuration tests.

---

## 2. Network, Firewall & Operational Security Guidelines
- **Firewall Rules:** Witness host allows inbound `443/tcp` (HTTPS) only, forwarding internally to `witness-api:8001` (`127.0.0.1`/Docker internal network); optionally allowlist only the Authority host's static IP/VPN subnet for `/witness/checkpoints` and `/witness/status`.
- **Private Network / VPN:** Prefer WireGuard/IPsec/cloud VPC peering between Authority and Witness in addition to HTTPS + HMAC-SHA256 + persistent nonce checks.
- **Certificate Lifecycle:** Caddy (`Caddyfile.witness`) automates ACME TLS issuance/renewal for public domains; for internal PKI, mount `witness.crt`/`witness.key` and distribute the CA bundle via `WITNESS_TLS_CA_BUNDLE`.
- **Outage & Recovery:** Authority queues checkpoints in `witness_delivery_queue` (`RETRYING`) with exponential backoff and delivers in strict `checkpoint_seq` order upon Witness recovery.

---

## 3. Honest Status Distinction
- **Architecture Prepared:** Separate Compose stacks, Caddy TLS proxy config, CA bundle verification, and production URL/key guards implemented.
- **Isolated HTTPS Test Completed:** `tests/test_two_host_https.py` verified real local TLS handshake with CA trust (`200`), untrusted cert rejection, expired cert rejection, and fail-closed production guards.
- **Separate-Host / Docker Test NOT Completed:** `docker` and `psql` are not installed on this workstation; multi-container/two-host deployment was not executed.
- **Production Infrastructure & Network Audit:** Not deployed; independent network/security review not performed.
