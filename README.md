# Bharat Trust Log (Prototype)

**Unstop Round 2 Submission — National Transparency Registry for Tamper-Evident Government Records**

- **Repository:** https://github.com/yuvrajmahajan2007/bharat-trust-log

> **Prototype Disclaimer:** Synthetic demonstration data only. Not an official government portal or certified registry.

---

## Live Deployment & Demo Access (Unstop Round 2)

| Component | URL / Details |
| :--- | :--- |
| **Live Web Frontend** | https://btl-web-cop4.onrender.com |
| **Live Independent Witness Node** | https://btl-witness.onrender.com/health |
| **Sample Verified Records** | `BTL-2026-000007`, `BTL-2026-000008`, `BTL-2026-000009` |

### Demo Credentials (RBAC)
- **Issuing Officer:** `officer.revenue` / `BharatTrust@2027`
- **Independent Auditor:** `auditor.demo` / `BharatTrust@2027`

### Team
- **Yuvraj Prafulla Mahajan** (Team Leader)
- **Yash Chaudhari**
- **Rohan Mahajan**
- **Yash Patil**

---

## Problem Statement & Proposed Solution

- **Problem:** Citizens, banks, and oversight auditors lack a fast, privacy-preserving mechanism to verify whether a government certificate, land extract, licence, or RTI reply is authentic—or whether a database record was silently altered, backdated, or deleted. Placing citizen records on a public blockchain introduces consensus overhead and risks exposing personal data.
- **Proposed Solution:** Bharat Trust Log adapts Certificate-Transparency-style cryptography (**SHA-256** salted canonical hashing, **Ed25519** signatures, **Merkle Tree** inclusion proofs, **RFC 9162** consistency proofs, and an **Independent Witness**) to provide mathematical tamper-evidence, rollback/split-view detection, and **in-browser offline verification** without tokens or mining.

## Key Features

- **SHA-256 Salted Commitments:** Deterministic canonical JSON serialization with a per-record 32-byte `commitment_salt` (kept private in the Authority DB).
- **Ed25519 Digital Signatures:** Authority record/checkpoint signing and independent Witness acceptance receipts (`cryptography`).
- **Merkle Tree Inclusion Proofs:** Unified RFC 9162 unbalanced Merkle Tree Hash (`0x00` leaf prefix, `0x01` internal node prefix).
- **RFC 9162 Consistency Proofs:** Interactive `SUBPROOF` verifier on `/auditor` proving append-only log extension between checkpoints without history rewrite or forks.
- **HMAC-Authenticated Independent Witness:** Separate FastAPI service (`backend/witness`) with its own database, HMAC-SHA256 + persistent DB nonce replay protection (`WitnessUsedNonce`), and rollback/fork rejection (`409 Conflict`).
- **QR Code Verification:** Server-generated verification QR codes (`qrcode` + `pillow`) and in-browser QR Verification URL Helper on `/verify`.
- **Offline WebCrypto Verification:** Zero-trust in-browser verification of `.btl-proof.json` bundles using the browser WebCrypto API (`frontend/src/lib/offlineVerifier.ts`).
- **Bilingual UI (English / Hindi):** Full English and Unicode Hindi (`हिंदी`) interface with persisted language preference (`frontend/src/lib/i18nDict.ts`).
- **Printable A4 Verified Certificate:** Browser-printable A4 verification certificate with embedded QR code and cryptographic proof summary (`frontend/src/components/VerifiedCertificate.tsx`).

## System Architecture & Technology Stack

Inspected directly from `backend/requirements.txt`, `frontend/package.json`, `docker-compose.yml`, and `render.yaml`:

- **Authority Service (`backend/app`, port `8000`):** Python 3.11, **FastAPI `0.115.6`**, **Uvicorn `0.34.0`**, **SQLAlchemy `2.0.36` + Alembic `1.14.0`** (`psycopg2-binary 2.9.10`), **Pydantic `2.10.4`**, **cryptography `44.0.0`** (SHA-256, Ed25519, scrypt RBAC), **qrcode `8.0` + Pillow `11.1.0`**, **httpx `0.28.1`**.
- **Independent Witness (`backend/witness`, port `8001`):** Separate FastAPI process & separate database (`witness/witness.db` in dev / PostgreSQL 16 in production), separate Ed25519 identity, HMAC-SHA256 + persistent nonce replay protection (`WitnessUsedNonce`), rollback/fork detection, and signed acceptance receipts.
- **Frontend (`frontend`, port `3000`):** **Next.js `16.5.3`**, **React `19.3.1`**, **TypeScript `^5`**, **Tailwind CSS `4.3.3`**, **lucide-react `^1.94.0`**, and **browser WebCrypto API** (`src/lib/offlineVerifier.ts`).
- **Database & Deployment:** SQLite for zero-config local development; **PostgreSQL 16** (`postgres:16-alpine`) via `docker-compose.yml` or managed PostgreSQL (e.g., Neon) with Alembic migrations (`0001`–`0006`); Render Blueprint (`render.yaml`).

## Privacy & Cryptography

- **Public Redaction & Secret Commitment Salts:** Public APIs (`GET /api/v1/records`, `GET /api/v1/records/{id}`) and the explorer redact PII (`recipient_name`, sensitive metadata keys) and **never** expose `commitment_salt` or `holder_token_hash`.
- **Token-Gated & Authenticated Offline Proof-Bundle Export:** `GET /api/v1/records/{id}/proof-bundle` requires either a valid citizen **holder token** (`?token=...` / `X-Holder-Token`, issued once in the officer response and embedded in the holder's QR URL, stored only as a SHA-256 hash) **or** authenticated `ISSUING_OFFICER` / `DEPARTMENT_ADMIN` RBAC (scoped to the same department), and includes `commitment_salt` inside `canonical_payload` so citizens can run offline WebCrypto SHA-256, Ed25519, Merkle inclusion, and Witness receipt verification in-browser.
- **Unified RFC 9162 Merkle Tree:** Both inclusion proofs (`§2.1.3`) and consistency proofs (`§2.1.4`) operate over a single unified RFC 9162 unbalanced Merkle Tree Hash (MTH) tree (`0x00` leaf prefix, `0x01` internal node prefix).
- **Integrity vs. Factual Truth:** Cryptographic verification proves byte-exact integrity since issuance—not external factual truth of underlying claims.

## Implemented API Endpoints (`/api/v1` & Witness)

- **Records & Proof Export:**
  - `POST /api/v1/records` — Anchor new record (`ISSUED`), linked amendment (`AMENDED`), or linked revocation (`REVOKED`) (RBAC `ISSUING_OFFICER`, tenant-scoped)
  - `GET /api/v1/records` & `GET /api/v1/records/{id}` — Public redacted record listing and detail
  - `GET /api/v1/records/department/protected` & `/{id}` — Unredacted department-scoped officer reads
  - `GET /api/v1/records/{id}/qr` — PNG or JSON verification QR code
  - `GET /api/v1/records/{id}/proof-bundle` — Holder-token-gated (`?token=...`) or authenticated officer/admin `.btl-proof.json` export (includes `commitment_salt`)
- **Verification, Audit & Checkpoints:**
  - `POST /api/v1/verify` — Public online SHA-256, Ed25519, chain-link & RFC 9162 Merkle inclusion verification
  - `GET /api/v1/audit/summary`, `/events`, `/keys`, `/consistency`, `POST /consistency/verify` — Full integrity scanner, alerts, public keys & RFC 9162 consistency proofs
  - `GET /api/v1/checkpoints`, `/latest`, `/queue`, `POST /sync`, `/retry` — Signed checkpoints & persistent Witness retry queue
  - `POST /api/v1/auth/login`, `/logout`, `GET /me`, `GET /api/v1/health` — Session auth & service health
- **Independent Witness (`:8001`):** `GET /health`, `POST /witness/checkpoints`, `GET /witness/latest`, `GET /witness/status`, `POST /witness/demo-epoch`

### Frontend Routes (`http://localhost:3000`)
- `/` — Transparency Dashboard & live telemetry
- `/verify` — Citizen Online/Offline Verification, QR URL helper & Printable Verified Certificate
- `/auditor` — Auditor Dashboard, Witness Receipts & Interactive RFC 9162 Consistency Inspector
- `/department` — Authenticated Department Issuance & Linked Amendment/Revocation Portal
- `/history` — Append-only Record & Audit Event History
- `/about` — Architecture & Cryptographic Trust Boundaries
- `/login` — Officer / Admin / Auditor RBAC Authentication

---

## Project Screenshots

### 1. Home Dashboard & Live Telemetry (`/`)
![Home Dashboard](docs/screenshots/01-home-dashboard.png)
*Live transparency telemetry showing 9 anchored synthetic records, 4 departments, `HEALTHY` integrity status, and `Log Node Online`.*

### 2. Online Citizen Verification (`/verify`)
![Online Verification](docs/screenshots/02-online-verification.png)
*Citizen verification for `BTL-2026-000001` returning `CRYPTOGRAPHICALLY VALID` across SHA-256 digest, Ed25519 signature, chain link, and Merkle inclusion proof.*

### 3. Zero-Trust Offline WebCrypto Verification (`/verify`)
![Offline WebCrypto Verification](docs/screenshots/03-offline-webcrypto-valid.png)
*In-browser WebCrypto verification of `.btl-proof.json` returning `VALID` with all 7 cryptographic and trust-anchor checks passing (`checkpoint #10, tree_size=9`).*

### 4. Interactive RFC 9162 Consistency Inspector (`/auditor`)
![RFC 9162 Consistency Inspector](docs/screenshots/04-rfc9162-auditor.png)
*Auditor consistency check comparing witnessed `CP#9 (size=7)` and `CP#10 (size=9)` with `5 SUBPROOF` transitions verified `VALID`.*

### 5. Bilingual Hindi Interface (`हिन्दी`)
![Hindi Interface](docs/screenshots/05-hindi-interface.png)
*Full Unicode Hindi localization with persisted language preference while preserving cryptographic hashes and technical identifiers.*

---

## Project Structure

```text
bharat-trust-log/
├── docker-compose.yml
├── README.md
├── backend/
│   ├── app/                     # Authority FastAPI service
│   │   ├── api/routes/          # health, records, verify, audit, checkpoints
│   │   ├── core/                # config, database
│   │   ├── models/              # GovernmentRecord, AuditEvent, SignedCheckpoint, WitnessDeliveryQueue
│   │   ├── schemas/             # Pydantic schemas
│   │   └── services/            # crypto, merkle, qr_service, integrity, checkpoint, retry_queue, service_auth
│   ├── witness/                 # Independent Witness FastAPI service & separate DB
│   │   ├── app.py
│   │   ├── crypto.py
│   │   ├── models.py
│   │   └── service.py
│   ├── scripts/
│   │   └── verify_cli.py        # Standalone offline .btl-proof.json CLI verifier
│   ├── tests/                   # Pytest suites (API, tampering, witness, retry queue, remote security)
│   ├── .env.authority.example
│   ├── .env.witness.example
│   └── requirements.txt
└── frontend/                    # Next.js (TypeScript + Tailwind CSS)
```

---

## 1. Local Development Setup

### Required Environment Variables (Names Only — Never Commit Real Secrets)

- **Authority (`backend/.env`, see `backend/.env.example` & `backend/.env.authority.example`):**
  - `APP_NAME`, `APP_ENV` (`development` for local SQLite/demo seeding), `DEBUG`, `API_V1_PREFIX`
  - `DATABASE_URL` (defaults to `sqlite:///./bharat_trust_log.db` in dev, or `postgresql+psycopg2://...`)
  - `CORS_ORIGINS`, `PUBLIC_VERIFY_BASE_URL`
  - `ED25519_PRIVATE_KEY_HEX`, `ED25519_PUBLIC_KEY_HEX`
  - `WITNESS_BASE_URL`, `WITNESS_PUBLIC_KEY_HEX`, `WITNESS_SHARED_SECRET`, `ALLOW_INSECURE_HTTP_WITNESS`
  - `DEMO_USER_PASSWORD` (used only in local/dev mode by `seed_demo_users_if_empty`)
- **Independent Witness (`backend/.env`, see `backend/.env.witness.example`):**
  - `WITNESS_ENV`, `WITNESS_DATABASE_URL` (defaults to `sqlite:///./witness/witness.db`)
  - `WITNESS_ED25519_PRIVATE_KEY_HEX`, `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX`, `WITNESS_SHARED_SECRET`
- **Frontend (`frontend/.env.local`, see `frontend/.env.example`):**
  - `NEXT_PUBLIC_API_URL` (e.g., `http://localhost:8000/api/v1`)

### Backend (Authority + Local Witness)

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # Windows PowerShell (use `source .venv/bin/activate` on Linux/macOS)
pip install -r requirements.txt
alembic upgrade head
```

Start the **Independent Witness** (port `8001`, separate `backend/witness/witness.db`):

```bash
uvicorn witness.app:app --host 127.0.0.1 --port 8001
```

Start the **Authority API** (port `8000`):

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` (Verify: `http://localhost:3000/verify`, Auditor: `http://localhost:3000/auditor`).

### Docker Compose (Full Stack with PostgreSQL 16)

```bash
docker compose up --build -d
```

Starts `postgres` (`:5432`), `witness-postgres` (`:5433`), `witness` (`:8001`), `backend` (`:8000`, runs `alembic upgrade head` automatically), and `frontend` (`:3000`).

---

## 2. Remote Independent Witness Deployment (Two Separate Machines / Cloud Servers)

### A. Key Generation & Trust Establishment

Generate two **separate** Ed25519 keypairs (one for Authority, one for Witness) and a 32-byte shared HMAC secret:

```bash
python -c "
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
import secrets
for role in ('AUTHORITY', 'WITNESS'):
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    print(role, 'PRIV:', priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()).hex())
    print(role, 'PUB :', pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex())
print('WITNESS_SHARED_SECRET:', secrets.token_hex(32))
"
```

1. **Authority Server (`backend/.env` based on `.env.authority.example`):**
   - Set `APP_ENV=production`
   - Set `ED25519_PRIVATE_KEY_HEX` and `ED25519_PUBLIC_KEY_HEX` to the Authority keypair.
   - Set `WITNESS_BASE_URL=https://witness.yourdomain.tld` (HTTPS is enforced in production for non-local hosts).
   - Set `WITNESS_PUBLIC_KEY_HEX` to the **Witness's public key** (never the witness private key).
   - Set `WITNESS_SHARED_SECRET` to the generated HMAC secret.

2. **Witness Server (`backend/.env` based on `.env.witness.example`):**
   - Set `WITNESS_ENV=production`
   - Set `WITNESS_DATABASE_URL` to the Witness's **own** PostgreSQL database.
   - Set `WITNESS_ED25519_PRIVATE_KEY_HEX` to the **Witness's private key**.
   - Set `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` to the **Authority's public key**.
   - Set `WITNESS_SHARED_SECRET` to the same HMAC secret.

### B. HTTPS & Firewall / Network Requirements

- Place the Witness behind a TLS reverse proxy (Nginx, Caddy, or cloud Load Balancer) terminating HTTPS on port `443` and forwarding to `127.0.0.1:8001`.
- Restrict Witness firewall ingress to port `443` (and optionally allowlist only the Authority server's static IP for `/witness/checkpoints` and `/witness/status`).
- Never expose `WITNESS_SHARED_SECRET` or any private key in frontend env vars (`NEXT_PUBLIC_*`), logs, or error responses.

### C. Recovery & Troubleshooting

- **Witness Unreachable:** Authority queues checkpoints in `witness_delivery_queue` (`RETRYING`) with exponential backoff and delivers them in strict `checkpoint_seq` order once the witness recovers.
- **Manual Retry:** Use the **Retry Pending Queue** button on `/auditor` or `POST /api/v1/checkpoints/retry`.
- **Receipt Invalid / Key Mismatch:** Verify `WITNESS_PUBLIC_KEY_HEX` on Authority matches `witness_public_key_hex` on Witness, and `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` on Witness matches Authority's `public_key_hex`.

---

## 3. Running Tests, Benchmarks & Pre-Demo Health Check

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe tests\benchmark_sprint5.py
.\.venv\Scripts\python.exe tests\pre_demo_healthcheck.py
```

```bash
cd frontend
node --experimental-strip-types tests/offlineVerifier.test.mjs
node --experimental-strip-types tests/sprint4BilingualAndQr.test.mjs
npm run build
```

---

## 4. Online, Offline & CLI Verification Guide

- **Online Verification (`/verify`):** Enter a record number (e.g., `BTL-2026-000009`) or paste a QR verification URL into the QR Helper, then click **Verify Authenticity**. Optionally click **Generate Verified Certificate** for a printable A4 certificate with QR code.
- **Offline WebCrypto Verification (`/verify`):** Download `.btl-proof.json` (`GET /api/v1/records/BTL-2026-000009/proof-bundle`), switch to **Verify Offline (In-Browser)**, supply pinned Authority/Witness public keys, and verify locally without contacting the Authority backend.

### Cryptographic Attack Simulator (Dry-Run) on `/auditor`

The Auditor Dashboard (`/auditor`) includes a strictly **read-only, non-destructive** adversarial simulator (`frontend/src/components/CryptographicAttackSimulator.tsx`) that demonstrates tamper resistance in memory without modifying live database records or checkpoints:
- **Simulate Record Tampering:** Mutates an in-memory copy of a verified record and computes its WebCrypto SHA-256 digest, returning `INVALID — HASH_TAMPERING_DETECTED`.
- **Simulate Split-View / Fork Attack:** Constructs a conflicting `merkle_root` at the current `checkpoint_seq` / `tree_size` and validates it against `POST /api/v1/audit/consistency/verify`, demonstrating `409 Conflict` / fork rejection.
- **Simulate Replay Attack:** Generates a fresh `X-BTL-Nonce` + `X-BTL-Timestamp` preview and demonstrates how reusing the nonce is rejected by `WitnessUsedNonce` replay protection.

### Standalone Offline CLI Verifier (`backend/scripts/verify_cli.py`)

Verify any exported `.btl-proof.json` bundle from the terminal without contacting the Authority or Witness servers:

```bash
python backend/scripts/verify_cli.py path/to/record.btl-proof.json \
  --authority-pub-key <AUTHORITY_ED25519_PUBLIC_KEY_HEX> \
  --witness-pub-key <WITNESS_ED25519_PUBLIC_KEY_HEX>
```

- `--authority-pub-key` and `--witness-pub-key` are optional (falls back to keys embedded in the bundle with a `[WARN]` notice if omitted).
- Independently verifies 4 checks and exits `0` (`VALID`) or `1` (`INVALID`):
  1. **SHA-256 Salted Canonical Commitment** (`canonical_payload` including `commitment_salt` vs. `document_hash`)
  2. **Ed25519 Authority Signature** (record signature + checkpoint signature)
  3. **RFC 9162 Merkle Inclusion Proof** (`0x00` leaf / `0x01` internal node prefix against `checkpoint.merkle_root`)
  4. **Independent Witness Receipt Ed25519 Signature** (when `witness_receipt` is present in the bundle)

---

## 5. Measured Benchmark Results (Local Workstation)

Measured via `backend/tests/benchmark_sprint5.py` (isolated SQLite `TestClient` + read-only live HTTP):
- **Merkle Inclusion Proof Verification (64 leaves, `n=100`):** `0.020 ms` median (`0.021 ms` p95)
- **Checkpoint + Witness Receipt Ed25519 Verify (`n=100`):** `0.695 ms` median (`1.039 ms` p95)
- **Record Verification (`POST /api/v1/verify`):** `6.911 ms` median in-process (`n=30`); `19.911 ms` median live HTTP (`n=15`)
- **Proof Bundle Export (`GET .../proof-bundle`):** `64.687 ms` median in-process (`n=30`); `76.140 ms` median live HTTP (`n=15`)
- **Concurrent Record Listing (`GET /api/v1/records`, 8 workers, `n=40`):** `38.407 ms` median (`139.132 ms` p95)

---

## 6. Hackathon & Release Documentation
- [Vercel & Render Deployment Checklist](docs/VERCEL_RENDER_DEPLOYMENT_CHECKLIST.md)
- [Final Implementation Status](docs/FINAL_IMPLEMENTATION_STATUS.md)
- [Competition Demo Runbook](docs/COMPETITION_DEMO_RUNBOOK.md)
- [Backdating Discrepancy Detection Design](docs/BACKDATING_DETECTION_DESIGN.md)
- [Final Hackathon Release Report](docs/hackathon/FINAL_HACKATHON_RELEASE_REPORT.md)
- [Project Features & Evidence Matrix](docs/hackathon/PROJECT_FEATURES_AND_EVIDENCE.md)
- [Final Demo Quick Reference](docs/hackathon/FINAL_DEMO_QUICK_REFERENCE.md)
- [Sprint 5 Performance Benchmark Report](docs/hackathon/SPRINT_5_PERFORMANCE_BENCHMARK_REPORT.md)
- [Sprint 5 Security Evidence Matrix](docs/hackathon/SPRINT_5_SECURITY_EVIDENCE_MATRIX.md)
- [Sprint 6 Finalist Readiness Audit](docs/hackathon/SPRINT_6_FINALIST_READINESS_AUDIT.md)
- [Sprint 6 Judge Q&A (28 Questions)](docs/hackathon/SPRINT_6_JUDGE_QA_25_PLUS.md)
- [Sprint 6 Grand Finale Demo Script](docs/hackathon/SPRINT_6_GRAND_FINALE_DEMO_SCRIPT.md)
- [Sprint 6 Pre-Demo Checklist](docs/hackathon/SPRINT_6_PRE_DEMO_CHECKLIST.md)

### Known Limitations & Production Blockers
1. **PostgreSQL Deployment (Resolved for Cloud Prototype):** Live cloud PostgreSQL deployment on **Neon** (with Alembic migrations) is active in the prototype; self-hosted PostgreSQL 16 Docker cluster validation remains for government production pilots.
2. **Two-Host Authority + Witness HTTPS Deployment (Resolved for Cloud Prototype):** Separate cloud-hosted Authority and Independent Witness services communicating over HTTPS + HMAC-SHA256 are live on **Render**; mutual TLS (mTLS) across government network hosts remains for production pilots.
3. **External KMS/HSM Private-Key Custody:** `KeyProvider` abstraction is implemented; production requires an external KMS/HSM provider.
4. **Departmental SSO / OIDC Integration:** Local scrypt RBAC is implemented; government pilots require e-Pramaan / departmental OIDC.
5. **Independent Third-Party Security Audit** and **Proof-Bundle Tree Caching** at scale.
