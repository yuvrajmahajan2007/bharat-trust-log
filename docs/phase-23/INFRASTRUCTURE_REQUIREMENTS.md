# Hardware & Infrastructure Requirements — Bharat Trust Log

**Date:** 2026-12-18  
**Current Status:** Local workstation lacks Docker, PostgreSQL 16, WSL Linux, OpenSSL CLI, and has `13.38 GB` free on `C:` with `is_admin = false`.

| Component | Minimum Requirement | Purpose |
| --- | --- | --- |
| **Development Workstation** | `>= 25 GB` free disk on `C:`, Windows Admin/UAC approval, WSL2 enabled, Windows restart | Install Docker Desktop & PostgreSQL 16 for local container validation |
| **PostgreSQL 16** | Separate Authority (`btl_authority`) & Witness (`btl_witness`) PG 16 instances | MVCC concurrency, `WitnessUsedNonce` uniqueness, Alembic `0001`+`0002` |
| **Two Separate Hosts** | Host A (Authority + Frontend), Host B (Witness + Caddy TLS Proxy) on separate VMs/hosts | Eliminate single-host compromise; enforce network trust boundary |
| **Internal CA & mTLS PKI** | Internal Root/Intermediate CA (`step-ca`/departmental PKI) issuing separate TLS certs | Mutual TLS (`SEC-06`) separate from Ed25519 signing keys |
| **External KMS / HSM** | FIPS 140-2/3 Level 3 HSM (PKCS#11) or cloud KMS with distinct Authority/Witness keys | Hardware-backed key custody (`SEC-05`) |
| **Backup & Recovery** | Encrypted off-host PG `pg_dump` storage + separate HSM M-of-N key backup | Point-in-time DB recovery without exposing private keys |
