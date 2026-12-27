# Deployment Topology & Trust Boundaries — Bharat Trust Log

**Date:** 2026-12-18  
**Status:** Target Architecture (Not Yet Deployed Externally)

```text
[Citizen / Auditor Browser]
         | HTTPS (Public Read/Verify)
         v
[Host A: Authority Zone]
  - Next.js Frontend (:3000 behind TLS)
  - FastAPI Authority API (:8000) -> Authority PG 16 (Internal :5432)
  - Authority KMS/HSM Key Compartment (auth-ed25519-vN)
         |
         | Outbound HTTPS + mTLS (Client Cert: authority.example.gov.in)
         | + HMAC-SHA256 + Persistent Nonce + Signed Checkpoint
         v (Firewall: Allow 443/tcp ONLY from Host A IP/VPN)
[Host B: Independent Witness Zone]
  - Caddy Reverse Proxy (:443, client_auth require_and_verify, X-BTL-Proxy-Secret)
  - Witness FastAPI (:8001, internal only) -> Witness PG 16 (Internal :5432)
  - Witness KMS/HSM Key Compartment (witness-ed25519-vN)
```

- **Service Identity Separation:** Authority (`authority.example.gov.in`) and Witness (`witness.example.gov.in`) use distinct TLS leaf certs, distinct Ed25519 signing keys, distinct PostgreSQL 16 databases, and separate administrative access.
