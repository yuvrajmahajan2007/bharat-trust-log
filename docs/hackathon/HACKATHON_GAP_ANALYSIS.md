# INCURSION 2027 — Comprehensive Gap Analysis

**Project:** Bharat Trust Log  
**Date:** 2026-12-18  
**Workspace:** `C:\Users\yuvra\.gemini\antigravity\scratch\bharat-trust-log`  
**Audit Basis:** Direct inspection of 69 backend files, 17 frontend files, `74 passed / 1 skipped` pytest suite, and live local services.

---

## 1. Genuinely Implemented & Tested Features
- **SHA-256 Record Commitments & Hash Chain:** Canonical JSON (`sort_keys=True`, `separators=(",", ":")`) -> `document_hash` + `previous_hash` chain (`app/services/crypto.py`, `app/api/routes/records.py`).
- **Ed25519 Signatures & Key Versioning:** Authority & Witness use distinct Ed25519 keypairs (`LocalDevKeyProvider` with key rotation & historical verification in `app/services/key_manager.py`, `witness/crypto.py`).
- **Merkle Inclusion & RFC 9162 Consistency Proofs:** Legacy padded `compute_merkle_root` + `get_inclusion_proof` (`app/services/merkle.py`) preserved alongside RFC 9162 unbalanced `MTH` (`compute_rfc9162_root`), `SUBPROOF` (`generate_rfc9162_consistency_proof`), `verify_rfc9162_consistency_proof`, `WitnessCheckpointRfc9162` persistence, and `GET /api/v1/audit/consistency`.
- **Independent Witness & Persistent Retry Queue:** Separate FastAPI service (`witness/app.py`, `witness/service.py`) with its own SQLite DB, signed acceptance receipts, rollback/fork/split-view rejection, persistent `WitnessDeliveryQueue` (`app/services/retry_queue.py`), and `WitnessUsedNonce` DB replay protection (`app/services/service_auth.py`).
- **Local Auth, RBAC & Tenant Isolation:** `scrypt` salted password hashing, short-lived `AuthSession` tokens, logout revocation, `ISSUING_OFFICER`/`DEPARTMENT_ADMIN`/`AUDITOR` roles, and department checks (`app/services/auth.py`).
- **TLS/mTLS Foundation:** `build_authority_ssl_context`, `build_witness_ssl_context`, `WITNESS_TLS_EXPECTED_IDENTITY`, and authenticated proxy headers (`X-BTL-Proxy-Secret` in `app/services/mtls.py`).
- **Frontend (Next.js 16 + Tailwind):** 7 functional pages (`/`, `/login`, `/department`, `/verify`, `/auditor`, `/history`, `/about`) + EN/HI toggle (`src/lib/i18n.tsx`).

## 2. Partially Implemented Features
- **Hindi (`hi`) Localization (`src/lib/i18n.tsx`):** Covers ~37 top-level nav/header strings; form labels, table headers, and cryptographic result explanations on `/verify`, `/auditor`, `/department`, and `/history` remain English-only.
- **QR Verification (`verify/page.tsx`):** Supports `?record=...&hash=...` URL query parameters and server-generated QR PNGs, but lacks an in-browser camera QR scanner or QR image / offline proof-bundle upload.
- **RFC 9162 Auditor Visibility (`auditor/page.tsx`):** Backend `GET /api/v1/audit/consistency` and `WitnessCheckpointRfc9162` exist and pass tests, but `/auditor` UI does not yet render an interactive RFC 9162 consistency proof inspector.
- **PostgreSQL 16 & Two-Host mTLS (`alembic/`, `deploy/`):** Migrations (`0001`, `0002`), Compose templates, and Caddyfile exist, but `docker` and `psql` are not installed locally (`test_postgresql_live_migration_and_write` skipped).

## 3. Documentation-Only / Unverified Externally
- External KMS/HSM (`ExternalKmsHsmAdapter` is a fail-closed stub).
- Departmental SSO/OIDC (local accounts only).
- True two-host deployment, live PostgreSQL 16 concurrency, and independent third-party audit.

## 4. Missing High-Impact Hackathon Differentiators
1. **Zero-Trust Offline Proof Bundle & Client-Side Verification:** Currently `/verify` trusts the Authority backend's `POST /api/v1/verify` response. Downloading a self-contained `.btl-proof.json` (record + Ed25519 signature + Merkle inclusion proof + Witness receipt) and verifying it **purely in-browser via WebCrypto** (even with the backend stopped) makes the trust model immediately undeniable to judges.
2. **Privacy-Preserving Public Redaction (`recipient_name`):** `GET /api/v1/records` currently returns `recipient_name` publicly without auth. Salted recipient commitment / masked public view (`R*** S***`) protects PII while preserving cryptographic verifiability.
3. **Interactive Auditor RFC 9162 Inspector & Safe Sandbox Tamper Demo:** Lets judges visually verify `SUBPROOF` transitions (`first_size -> second_size`) and trigger an *ephemeral/in-memory* tamper-detection preview without risking the live 9-record DB.
4. **Citizen Certificate Print / PDF + Offline QR Receipt:** Printable synthetic certificate with embedded QR + cryptographic receipt ID.
