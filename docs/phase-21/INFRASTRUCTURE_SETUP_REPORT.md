# Infrastructure Setup Report — Phase 21

**Date:** 2026-12-18  
**Host:** Microsoft Windows 11 Home Single Language (`10.0.26300`, `64-bit`)

## 1. Observed Environment Inventory
- **Shell Privileges:** Non-elevated (`is_admin = false`)
- **Free Disk Space (`C:`):** `13.44 GB`
- **Available Runtimes:** Python `3.11.0` (`.venv`), Node.js `v24.19.0`, npm `11.17.0`, `winget`, `wsl`
- **Missing Infrastructure Tools:** `docker` (`NOT_FOUND`), `psql` (`NOT_FOUND`), `openssl` (`NOT_FOUND`), PostgreSQL Windows services (`none`)

## 2. Prepared Infrastructure Templates
- [docker-compose.isolated-validation.yml](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/docker-compose.isolated-validation.yml) — Isolated PostgreSQL 16 (`authority-test-db:5433`, `witness-test-db:5434`), persistent volumes (`auth_test_pg`, `wit_test_pg`), `pg_isready` health checks, `witness-test-api`, and `authority-test-api`.
- [generate_test_mtls_certs.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/deploy/generate_test_mtls_certs.py) — Python `cryptography.x509` disposable CA/Authority/Witness cert generator (no `openssl` binary required).

## 3. Operator Installation Requirements (Requires UAC / Admin Approval)
1. Free additional disk space on `C:` (recommended `>= 25 GB` free before Docker Desktop + WSL2 VHDX).
2. Run an **elevated** PowerShell (`Run as Administrator`) and install Docker Desktop (`winget install Docker.DockerDesktop`) or PostgreSQL 16 (`winget install PostgreSQL.PostgreSQL.16`).
3. Enable WSL2 / Virtual Machine Platform if prompted and **restart Windows**.
4. Once Docker Desktop is running, launch the isolated test stack: `docker compose -f deploy/docker-compose.isolated-validation.yml up -d --build`.
