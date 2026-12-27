# Two-Host Authority / Witness Deployment Plan

**Date:** 2026-12-18  
**Status:** Deployment Templates & mTLS Implemented Locally; Two-Host Validation **OPEN**

## 1. Host Separation & Network Boundaries
- **Host A (Authority):** Runs `authority-db` (PostgreSQL 16, internal only), `authority-api` (`8000` behind TLS reverse proxy), and `frontend` (`3000`). Egress allowed only to Host B (`443/tcp` HTTPS/mTLS).
- **Host B (Independent Witness):** Runs `witness-db` (separate PostgreSQL 16, internal only), `witness-api` (`8001` localhost/Docker internal only), and `witness-tls-proxy` (Caddy `443/tcp` with `client_auth` `require_and_verify`).
- **Firewall Rules:** Host B inbound `443/tcp` restricted to Host A's static IP / WireGuard/VPC subnet; Witness DB port `5432` never exposed externally.

## 2. PKI, mTLS & Key Separation
- **Identity Separation:** TLS certificates (`authority.example.gov.in`, `witness.example.gov.in`) and TLS private keys are strictly separate from Ed25519 signing keys.
- **Certificate Lifecycle:** Provision leaf certs via internal PKI (`step-ca`/departmental CA), monitor `notAfter` expiry (alert at 30/14/7 days), rotate leaf certs automatically before expiry, support overlapping dual-CA bundles during CA rotation, and revoke compromised certs via CA removal + `WITNESS_PROXY_SHARED_SECRET` rotation.
- **Unresolved Blocker:** Two separate hosts/VMs, DNS, and internal PKI certificates have not yet been provisioned.
