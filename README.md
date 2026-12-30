# Bharat Trust Log (Prototype)

**Unstop Round 2 Submission — National Transparency Registry for Tamper-Evident Government Records**

- **Repository:** https://github.com/yuvrajmahajan2007/bharat-trust-log

> **Prototype Disclaimer:** Synthetic demonstration data only. Not an official government portal or certified registry. Bharat Trust Log proves cryptographic logging, byte-exact integrity, and linked version history—not the external factual truth of underlying claims.

---

## Live Deployment & Demo Access (Round 2)

| Component | URL / Details |
| :--- | :--- |
| **Live Web Frontend** | https://btl-web-cop4.onrender.com/ |
| **Live Authority Backend API** | https://btl-api-bco2.onrender.com/api/v1/health |
| **Live Independent Witness Node** | https://btl-witness.onrender.com/health |
| **Sample Verified Records** | `BTL-2026-000007`, `BTL-2026-000008`, `BTL-2026-000009` |
| **Sample Linked Amendment** | `BTL-2026-000003` (`ISSUED`) → `BTL-2026-000006` (`AMENDED`) |
| **Sample Linked Revocation** | `BTL-2026-000010` (`ISSUED`) → `BTL-2026-000011` (`REVOKED`) |
| **Sample Backdating Alert** | `BTL-2026-000012` (`SUSPICIOUS_BACKDATING_REVIEW_REQUIRED`) |
| **Sample QR + Offline Bundle** | `BTL-2026-000013` |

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

- **Problem:** Citizens, banks, and oversight auditors lack a fast, privacy-preserving way to verify whether a government certificate, land extract, licence, or RTI reply was genuinely logged, whether it was silently altered, deleted, or backdated after issuance, and whether later corrections were recorded transparently. Placing citizen records on a public blockchain introduces consensus overhead and risks exposing personal data.
- **Proposed Solution:** Bharat Trust Log adapts Certificate-Transparency-style cryptography (**SHA-256** salted canonical hashing, **Ed25519** digital signatures, unified **RFC 9162** Merkle inclusion & consistency proofs, and an **Independent Witness** with its own separate database) to provide mathematical tamper-evidence, rollback/fork detection, linked version history, and **in-browser WebCrypto proof verification** without tokens or mining.

---

## Key Features

- **Multi-Department Record Issuance (`/department`):** Role-scoped issuance across mock departments (`State Revenue & Land Records`, `Municipal Administration`, etc.) with stable identifiers (`BTL-YYYY-NNNNNN` + UUID).
- **SHA-256 Salted Commitments:** Deterministic canonical JSON serialization with a private per-record 32-byte `commitment_salt` (kept in the Authority DB and never exposed on public endpoints).
- **Ed25519 Digital Signatures:** Separate Ed25519 identities for Authority record/checkpoint signing and Independent Witness acceptance receipts (`cryptography`).
- **Unified RFC 9162 Merkle Tree, Advanced Explorer & Consistency Inspector (`/verify`, `/auditor`):** Unbalanced Merkle Tree Hash (`0x00` leaf prefix, `0x01` internal node prefix) with an interactive level-by-level Merkle Tree Explorer (`L0 → Root` propagation, in-memory leaf/sibling tamper preview, 1-click Reset — **LIVE VERIFIED**) and `SUBPROOF` consistency verification.
- **Independent Witness & Automatic Monitor:** Separate FastAPI service (`backend/witness`) with its own database, HMAC-SHA256 + persistent nonce replay protection (`WitnessUsedNonce`), rollback/fork rejection (`409 Conflict`), and background integrity monitoring (`MonitorAlert`).
- **Correction & Revocation History (`/history`, `/verify`):** Corrections (`AMENDED`) and revocations (`REVOKED`) append new linked versions rather than overwriting prior records; verifying a superseded parent shows a version notice.
- **Backdating Discrepancy Detection:** Compares optional `claimed_issue_date` against trusted checkpoint timestamps and raises `SUSPICIOUS_BACKDATING_REVIEW_REQUIRED` / `CLAIMED_ISSUE_DATE_PRECEDES_LOG_DATE` alerts on `/verify` and `/auditor`.
- **Citizen QR Scanner, Verification & Printable A4 Certificate (`/verify`):** Supports camera QR scanning (`jsqr` via `getUserMedia` with automatic track stop on decode/close/unmount), PNG/JPG QR image upload, URL/manual record ID fallback, English/Hindi labels, in-memory-only holder-token privacy (no `localStorage`/`sessionStorage`), `.btl-proof.json` export, and printable A4 certificates (**LIVE VERIFIED**).
- **Offline Proof-Bundle Verification & Bundle Metadata Consistency:** Client-side WebCrypto verifier ([offlineVerifier.ts](frontend/src/lib/offlineVerifier.ts)) and standalone CLI ([verify_cli.py](backend/scripts/verify_cli.py)) verify SHA-256, Ed25519, Merkle inclusion, Witness receipts, and cross-validate duplicated metadata (`record_number`, `log_index`, `version`, `tree_size`, `log_id`, `checkpoint_seq`).
- **Expanded Security Attack Arena & 1,000-Case Engine (`/auditor`):** 11 read-only dry-run scenarios (3 original + 8 WebCrypto Attack Lab scenarios) plus a seeded Mulberry32 1,000-case randomized attack engine (**LIVE VERIFIED**).
- **Bilingual UI (English / Hindi):** Full English and Unicode Hindi (`हिन्दी`) interface with persisted language preference.

---

## System Architecture & Technology Stack

Inspected directly from `backend/requirements.txt`, `frontend/package.json`, `backend/app/core/config.py`, `backend/witness/app.py`, and `docker-compose.yml`:

- **Authority Service (`backend/app`, port `8000`):** Python `3.11+`, **FastAPI `0.115.6`**, **Uvicorn `0.34.0`**, **SQLAlchemy `2.0.36` + Alembic `1.14.0`** (`psycopg2-binary 2.9.10`), **Pydantic `2.10.4`**, **pydantic-settings `2.7.1`**, **cryptography `44.0.0`**, **qrcode `8.0` + Pillow `11.1.0`**, **httpx `0.28.1`**.
- **Independent Witness (`backend/witness`, port `8001`):** Separate FastAPI process & separate database (`sqlite:///./witness/witness.db` in dev, PostgreSQL 16 in production), separate Ed25519 keypair, HMAC-SHA256 + persistent nonce replay protection (`witness_used_nonces`), rollback/fork rejection, and signed acceptance receipts.
- **Frontend (`frontend`, port `3000`):** **Next.js `16.5.3`**, **React `19.3.1`**, **TypeScript `^5`**, **Tailwind CSS `4.3.3`**, **lucide-react `^1.94.0`**, **jsQR `^1.4.0`**, and **browser WebCrypto API** (`frontend/src/lib/offlineVerifier.ts`).
- **Databases:** SQLite for zero-config local development; **PostgreSQL 16** for local PostgreSQL, Docker Compose, or cloud deployment (Neon + Render).

### Important Offline Verification Explanation

- **No-API Verification When Loaded:** Once `/verify` is open in the browser and Trusted Authority/Witness public keys are pinned (or pasted), verifying a downloaded `.btl-proof.json` bundle executes locally via WebCrypto with **zero network requests**. Alternatively, use `backend/scripts/verify_cli.py` from the terminal.
- **No Offline Page Reload:** Reloading `/verify` while disconnected from the internet is **not supported** because the Next.js frontend does not register a Service Worker or offline page cache.
- **Freshness Limitation:** Offline verification only proves inclusion up to the embedded checkpoint's timestamp; it **cannot prove** that no newer amendment or revocation was logged after that checkpoint.

---

## Privacy & Cryptography

- **Public Redaction & Secret Commitment Salts:** Public APIs (`GET /api/v1/records`, `GET /api/v1/records/{id}`) and the explorer redact PII (`recipient_name`, sensitive metadata keys) and **never** expose `commitment_salt` or `holder_token_hash`.
- **Token-Gated & Authenticated Offline Proof-Bundle Export:** `GET /api/v1/records/{id}/proof-bundle` requires either a valid citizen **holder token** (`?token=...` / `X-Holder-Token`, issued once in the officer response and embedded in the holder's QR URL, stored only as a SHA-256 hash) **or** authenticated `ISSUING_OFFICER` / `DEPARTMENT_ADMIN` RBAC (scoped to the same department), and includes `commitment_salt` inside `canonical_payload` so citizens can run offline WebCrypto SHA-256, Ed25519, Merkle inclusion, and Witness receipt verification in-browser.
- **Unified RFC 9162 Merkle Tree:** Both inclusion proofs (`§2.1.3`) and consistency proofs (`§2.1.4`) operate over a single unified RFC 9162 unbalanced Merkle Tree Hash (MTH) tree (`0x00` leaf prefix, `0x01` internal node prefix).
- **Integrity vs. Factual Truth:** Cryptographic verification proves byte-exact integrity since issuance—not external factual truth of underlying claims.

---

## Run Bharat Trust Log Locally on Windows (Without Docker)

Use this guide to run the complete stack (Independent Witness, Authority API, and Next.js Frontend) natively on Windows using **PowerShell** or **CMD**—no Docker or WSL required.

### Quick-Start Checklist
- [ ] Install **Git**, **Python 3.11+**, **Node.js 20+ (with npm)**, and **PostgreSQL 16+** *(or use SQLite fallback for zero-DB setup)*.
- [ ] Clone the repository and create `backend/.env` and `frontend/.env.local`.
- [ ] Create local PostgreSQL databases (if using PostgreSQL) and run `alembic upgrade head`.
- [ ] Start **Terminal 1 (Witness on `:8001`)** → **Terminal 2 (Authority on `:8000`)** → **Terminal 3 (Frontend on `:3000`)**.
- [ ] Verify `/health`, `/api/v1/health`, `/api/v1/audit/summary`, and `http://localhost:3000`.

### 1. Prerequisites & Supported Versions

| Tool | Supported Version | Purpose |
| :--- | :--- | :--- |
| **Git** | `2.40+` | Clone the repository |
| **Python** | `3.11+` (`3.11.0` tested) | Authority API, Witness service, Alembic migrations, CLI verifier |
| **Node.js & npm** | Node `20+` / `22+` (`v24.19.0` tested) | Next.js frontend & WebCrypto unit tests |
| **PostgreSQL** | `16+` *(optional for dev)* | Local Authority & Witness databases (`sqlite` works out-of-the-box if omitted) |

### 2. Clone Repository

**PowerShell / CMD:**
```powershell
git clone https://github.com/yuvrajmahajan2007/bharat-trust-log.git
cd bharat-trust-log
```

### 3. Database Setup (PostgreSQL or SQLite)

**Option A — Local PostgreSQL 16 (Recommended for full parity):**
Open **SQL Shell (`psql`)** or run `psql -U postgres` and create separate users/databases for Authority and Witness:
```sql
CREATE USER btl_user WITH PASSWORD 'btl_local_password';
CREATE DATABASE bharat_trust_log OWNER btl_user;

CREATE USER btl_witness_user WITH PASSWORD 'btl_witness_local_password';
CREATE DATABASE bharat_trust_log_witness OWNER btl_witness_user;
```

**Option B — Zero-Config SQLite (Fastest Local Fallback):**
If PostgreSQL is not installed, omit `DATABASE_URL` and `WITNESS_DATABASE_URL` (or set `DATABASE_URL=sqlite:///./bharat_trust_log.db` and `WITNESS_DATABASE_URL=sqlite:///./witness/witness.db`).

### 4. Backend Environment Configuration (`backend/.env`)

Create `backend\.env` (copy from `backend\.env.example` or write the safe local dev config below; **never commit real secrets**):

**PowerShell:**
```powershell
Copy-Item backend\.env.example backend\.env
```
**CMD:**
```cmd
copy backend\.env.example backend\.env
```

Edit `backend\.env` for local Windows development:
```ini
APP_NAME=Bharat Trust Log API
APP_ENV=development
DEBUG=true
API_V1_PREFIX=/api/v1

# Use PostgreSQL (Option A) OR SQLite (Option B: sqlite:///./bharat_trust_log.db)
DATABASE_URL=postgresql+psycopg2://btl_user:btl_local_password@localhost:5432/bharat_trust_log

CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]
PUBLIC_VERIFY_BASE_URL=http://localhost:3000/verify

# Local Witness connection
WITNESS_ENV=development
WITNESS_DATABASE_URL=postgresql+psycopg2://btl_witness_user:btl_witness_local_password@localhost:5432/bharat_trust_log_witness
WITNESS_BASE_URL=http://127.0.0.1:8001
ALLOW_INSECURE_HTTP_WITNESS=true
WITNESS_SHARED_SECRET=local-dev-witness-secret-change-me

# Optional: leave blank in development to auto-generate local dev Ed25519 keys
ED25519_PRIVATE_KEY_HEX=
ED25519_PUBLIC_KEY_HEX=
WITNESS_PUBLIC_KEY_HEX=
WITNESS_ED25519_PRIVATE_KEY_HEX=
TRUSTED_AUTHORITY_PUBLIC_KEY_HEX=

# Optional local demo login password (development only; defaults to DemoPass#2026 if unset in dev)
DEMO_USER_PASSWORD=BharatTrust@2027
```

**Environment Variable Reference:**
- `APP_ENV` / `WITNESS_ENV`: Set `development` for local setup (enables safe dev key/secret fallbacks; `production` fails closed if keys/secrets are missing).
- `DATABASE_URL` / `WITNESS_DATABASE_URL`: Separate SQLAlchemy URLs for Authority and Witness.
- `CORS_ORIGINS`: JSON array of allowed frontend origins (`http://localhost:3000`).
- `PUBLIC_VERIFY_BASE_URL`: Base URL embedded in generated verification QR codes.
- `WITNESS_BASE_URL` / `ALLOW_INSECURE_HTTP_WITNESS`: Witness URL (`http://127.0.0.1:8001` locally; HTTPS required in production).
- `WITNESS_SHARED_SECRET`: Shared HMAC-SHA256 secret authenticating Authority-to-Witness requests.
- `ED25519_PRIVATE_KEY_HEX` / `ED25519_PUBLIC_KEY_HEX`: Authority Ed25519 keypair (hex).
- `WITNESS_ED25519_PRIVATE_KEY_HEX` / `WITNESS_PUBLIC_KEY_HEX` / `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX`: Witness signing keypair and pinned public keys.
- `DEMO_USER_PASSWORD`: Local/dev demo password used when seeding `officer.revenue` and `auditor.demo`.

### 5. Python Virtual Environment, Dependencies & Migrations

Run once in `backend\`:

**PowerShell:**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
```

**CMD:**
```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
alembic upgrade head
```

*(Note: Witness tables are created automatically on startup by `witness/app.py`. To seed the local demo users `officer.revenue` and `auditor.demo` if the `users` table is empty, run `python -c "from app.core.database import SessionLocal; from app.services.seed import seed_demo_users_if_empty; db = SessionLocal(); print(seed_demo_users_if_empty(db)); db.close()"` inside `backend\`.)*

### 6. Frontend Environment & Dependencies

Open a **new terminal at the repository root** (`bharat-trust-log\`), then create `frontend\.env.local` from `frontend\.env.example` (`NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1`) and install npm packages:

**PowerShell:**
```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
```

**CMD:**
```cmd
cd frontend
copy .env.example .env.local
npm install
```

### 7. Start All Services (3 Separate Terminals, Strict Startup Order)

Start **Witness first**, then **Authority**, then **Frontend**.

#### Terminal 1 — Independent Witness (`http://127.0.0.1:8001`)

> **Environment Loading Note:** `backend/witness/app.py` reads environment variables directly via `os.getenv()` and does **not** automatically load `backend/.env`.
> - **SQLite default:** Works out of the box with no extra exports (`sqlite:///./witness/witness.db`, `WITNESS_ENV=development`).
> - **PostgreSQL or custom keys/secrets:** Export `WITNESS_DATABASE_URL` and your Witness keys/secret in Terminal 1 before starting Uvicorn.

**PowerShell:**
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
# Optional (only if using PostgreSQL or custom Witness keys/secret instead of SQLite defaults):
# $env:WITNESS_ENV="development"
# $env:WITNESS_DATABASE_URL="postgresql+psycopg2://btl_witness_user:<LOCAL_WITNESS_PASSWORD>@localhost:5432/bharat_trust_log_witness"
# $env:WITNESS_SHARED_SECRET="<LOCAL_DEV_SHARED_SECRET>"
uvicorn witness.app:app --host 127.0.0.1 --port 8001
```
**CMD:**
```cmd
cd backend
.venv\Scripts\activate.bat
REM Optional (only if using PostgreSQL or custom Witness keys/secret instead of SQLite defaults):
REM set WITNESS_ENV=development
REM set WITNESS_DATABASE_URL=postgresql+psycopg2://btl_witness_user:<LOCAL_WITNESS_PASSWORD>@localhost:5432/bharat_trust_log_witness
REM set WITNESS_SHARED_SECRET=<LOCAL_DEV_SHARED_SECRET>
uvicorn witness.app:app --host 127.0.0.1 --port 8001
```

#### Terminal 2 — Authority API (`http://127.0.0.1:8000`)
**PowerShell:**
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
**CMD:**
```cmd
cd backend
.venv\Scripts\activate.bat
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### Terminal 3 — Next.js Frontend (`http://localhost:3000`)
**PowerShell / CMD:**
```powershell
cd frontend
npm run dev
```

### 8. Verify Local Setup

1. **Witness Health:** Open `http://127.0.0.1:8001/health` → expect `{"status":"healthy","service":"bharat-trust-log-witness",...}`.
2. **Authority Health & DB:** Open `http://127.0.0.1:8000/api/v1/health` → expect `{"status":"healthy","database":"connected",...}`.
3. **Audit Summary:** Open `http://127.0.0.1:8000/api/v1/audit/summary` → confirm `witness_health: "ONLINE"`.
4. **Frontend-to-Backend:** Open `http://localhost:3000`, sign in at `/login` as `officer.revenue`, issue one synthetic record on `/department`, click **Open Verification Page →**, and verify it returns `VALID`.

### 9. Troubleshooting (Windows)

- **PowerShell `Activate.ps1` blocked (`ExecutionPolicy`):** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` in PowerShell, or use CMD (`.venv\Scripts\activate.bat`).
- **Python version / `psycopg2-binary` wheel error:** Ensure `python --version` is `3.11+` (64-bit) or upgrade pip (`python -m pip install --upgrade pip`).
- **PostgreSQL connection refused (`5432`):** Confirm the Windows `postgresql-x64-16` service is running in `services.msc`, or switch `DATABASE_URL` / `WITNESS_DATABASE_URL` to SQLite for local testing.
- **Port already in use (`8000`, `8001`, `3000`):** Find and stop the conflicting PID with `netstat -ano | findstr :8000` (or pass `--port 8002` and update `.env` / `.env.local`).
- **Missing env vars in `witness.app`:** Remember `witness/app.py` reads `os.getenv(...)` directly; if you put Witness vars in `backend/.env` and they aren't exported into the shell, export them in Terminal 1 (`$env:WITNESS_DATABASE_URL="..."` in PowerShell or `set WITNESS_DATABASE_URL=...` in CMD).
- **npm dependency errors:** Clear cache and retry (`npm cache clean --force` then `npm install`).

### 10. Safe Shutdown

1. Press `Ctrl + C` in **Terminal 3 (Frontend)**, **Terminal 2 (Authority)**, and **Terminal 1 (Witness)**.
2. Run `deactivate` in the Python terminals to exit `.venv`.

---

## Optional: Docker Compose Setup (Not Tested on Current Workstation)

> **Status Notice:** `docker-compose.yml` is provided for containerized PostgreSQL 16 + Witness + Authority + Frontend startup, **but Docker Compose has not been executed on the reference Windows audit workstation** (Docker Desktop and WSL 2 were not installed).

```powershell
docker compose up --build -d
```

Starts `postgres` (`:5432`), `witness-postgres` (`:5433`), `witness` (`:8001`), `backend` (`:8000`, runs `alembic upgrade head` automatically), and `frontend` (`:3000`).

---

## Remote Independent Witness Deployment (Two Separate Machines / Cloud Servers)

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

2. **Witness Service Process Environment (based on `backend/.env.witness.example`):**
   - `backend/witness/app.py` reads environment variables directly via `os.getenv()` and does **not** automatically load `backend/.env`. Production Witness variables must be configured in the actual service/process environment (for example, Render environment variables, systemd `EnvironmentFile`, or container/shell exports).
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

## Implemented API Endpoints (`/api/v1` & Witness)

- **Records & Proof Export:**
  - `POST /api/v1/records` — Anchor new record (`ISSUED`), linked amendment (`AMENDED`), or linked revocation (`REVOKED`) (RBAC `ISSUING_OFFICER`, department-scoped)
  - `GET /api/v1/records` & `GET /api/v1/records/{id}` — Public redacted record listing and detail
  - `GET /api/v1/records/department/protected` & `/{id}` — Unredacted department-scoped officer reads
  - `GET /api/v1/records/{id}/qr` — PNG or JSON verification QR code
  - `GET /api/v1/records/{id}/proof-bundle` — Holder-token-gated (`?token=...`) or authenticated officer/admin `.btl-proof.json` export (includes `commitment_salt`)
- **Verification, Audit, Monitor & Checkpoints:**
  - `POST /api/v1/verify` — Public online SHA-256, trusted Ed25519 signature, chain-link, backdating, and RFC 9162 Merkle inclusion verification (`VALID` / `INVALID` / `UNABLE_TO_VERIFY`)
  - `GET /api/v1/audit/summary`, `/events`, `/keys`, `/consistency`, `POST /consistency/verify` — Integrity scanner, public keys & RFC 9162 consistency proofs
  - `GET /api/v1/monitor/alerts` — Saved automatic background monitor alerts (RBAC `AUDITOR` / `DEPARTMENT_ADMIN`)
  - `GET /api/v1/checkpoints`, `/latest`, `/queue`, `POST /sync`, `/retry` — Signed checkpoints & persistent Witness retry queue
  - `POST /api/v1/auth/login`, `/logout`, `GET /me`, `GET /api/v1/health` — Session auth & service health
- **Independent Witness (`:8001`):** `GET /health`, `POST /witness/checkpoints`, `GET /witness/latest`, `GET /witness/status`, `POST /witness/demo-epoch`

### Frontend Routes
- `/` — Transparency Dashboard & live telemetry
- `/verify` — Citizen Online/Offline Verification, QR URL helper & Printable Verified Certificate
- `/auditor` — Auditor Dashboard, Monitor Alerts, Witness Receipts & RFC 9162 Consistency Inspector
- `/department` — Authenticated Department Issuance & Linked Amendment/Revocation Portal
- `/history` — Append-only Record & Audit Event History
- `/about` — Architecture & Cryptographic Trust Boundaries
- `/login` — Officer / Admin / Auditor RBAC Authentication

---

## Project Screenshots

*Captured directly from the live Sovereign Ledger production deployment (`https://btl-web-cop4.onrender.com`) using synthetic demonstration data only (no real holder tokens, private keys, or secrets).*

### 1. Sovereign Home Dashboard & Live Telemetry (`/`)
![Sovereign Home Dashboard](docs/screenshots/01-home-dashboard.png)
*Sovereign Navy hero and overlapping workspace sheet showing live transparency telemetry for 13 anchored synthetic records, 4 departments, `HEALTHY` integrity status, and `Log Node Online`.*

### 2. Online Citizen Verification (`/verify`)
![Online Verification for BTL-2026-000013](docs/screenshots/02-online-verification.png)
*Live citizen verification for `BTL-2026-000013` returning `VALID` across SHA-256 digest, trusted Ed25519 signature, hash chain link, Merkle inclusion proof, and witnessed checkpoint (`CP#11`, `Tree Size: 13`).*

### 3. Interactive Merkle Tree Explorer (`/verify`)
![Interactive Merkle Tree Explorer](docs/screenshots/06-merkle-tree-explorer.png)
*RFC 9162 inclusion proof explorer for `BTL-2026-000013` showing the 3-dot path legend, `L0–L2` hash propagation, sibling order, and non-destructive in-memory tamper preview controls.*

### 4. QR Scanner & Citizen Verification Form (`/verify`)
![Split Receipt-Card QR Scanner](docs/screenshots/07-qr-scanner.png)
*Live-origin QR Verification URL Helper paired with the split receipt-card QR Scanner (camera + PNG/JPG upload, local in-browser decoding).*

### 5. Zero-Trust Offline WebCrypto Verification (`/verify`)
![Offline WebCrypto Verification](docs/screenshots/03-offline-webcrypto-valid.png)
*In-browser WebCrypto verification of `.btl-proof.json` returning `VALID` with cryptographic and trust-anchor checks passing.*

### 6. Interactive RFC 9162 Consistency Inspector (`/auditor`)
![RFC 9162 Consistency Inspector](docs/screenshots/04-rfc9162-auditor.png)
*Auditor consistency check comparing witnessed checkpoints with `SUBPROOF` transitions verified `VALID`.*

### 7. Security Attack Arena (`/auditor`)
![Security Attack Arena with VECTOR 01 to 08](docs/screenshots/08-security-attack-arena.png)
*Non-destructive in-memory Security Attack Lab (`VECTOR 01–08` with `MERKLE`, `ROOT`, `METADATA`, and `SIGNATURE` category tags) alongside the 3 original dry-run simulator scenarios.*

### 8. 1,000-Case Randomized Attack Engine Results (`/auditor`)
![1,000-Case Automated Attack Engine Results](docs/screenshots/09-1000-case-engine.png)
*Deterministic synthetic audit (`seed=2027`, `200` clean controls / `800` synthetic attacks, `TP=800`, `TN=200`, `FP=0`, `FN=0`, `2054 ms`) with proportional confusion-matrix bar.*

### 9. Record History & Status Filters (`/history`)
![Record History with Status Filters](docs/screenshots/10-record-history.png)
*Append-only ledger displaying total/filtered count (`13 / 13`), category dropdown, search bar, and `ALL / ISSUED / AMENDED / REVOKED` filter chips.*

### 10. Trust Architecture Flow (`/about`)
![About Page Trust Architecture Flow](docs/screenshots/11-about-architecture.png)
*Four-stage `Authority → Append-Only Log → Independent Witness → Citizen Verifier` architecture diagram and prototype disclaimer.*

### 11. Bilingual Hindi Interface (`हिन्दी`)
![Hindi Interface](docs/screenshots/05-hindi-interface.png)
*Full Unicode Hindi localization with persisted language preference while preserving cryptographic hashes and technical identifiers.*

### 12. Mobile Responsive Interface (`390×844`)
![Mobile Responsive Home Dashboard](docs/screenshots/12-mobile-responsive.png)
*Zero-overflow mobile layout at `390×844` viewport width with collapsible navigation drawer and concise EN/HI search placeholder.*

---

## Project Structure

```text
bharat-trust-log/
├── docker-compose.yml
├── render.yaml
├── README.md
├── backend/
│   ├── app/                     # Authority FastAPI service
│   │   ├── api/routes/          # health, auth, users, records, verify, audit, monitor, checkpoints, demo
│   │   ├── core/                # config, database, key_provider
│   │   ├── models/              # GovernmentRecord, AuditEvent, MonitorAlert, SignedCheckpoint, User
│   │   ├── schemas/             # Pydantic schemas
│   │   └── services/            # crypto, merkle, qr_service, integrity, checkpoint, retry_queue, service_auth
│   ├── witness/                 # Independent Witness FastAPI service & separate DB
│   │   ├── app.py
│   │   ├── crypto.py
│   │   ├── models.py
│   │   └── service.py
│   ├── scripts/
│   │   ├── tamper_demo.py       # Local-only controlled tampering demonstration script
│   │   └── verify_cli.py        # Standalone offline .btl-proof.json CLI verifier
│   ├── tests/                   # Pytest suites (91 passed, 1 skipped) + benchmark_100k.py
│   ├── .env.example
│   ├── .env.authority.example
│   ├── .env.witness.example
│   └── requirements.txt
└── frontend/                    # Next.js 16 (TypeScript + Tailwind CSS 4)
    ├── .env.example
    ├── vercel.json
    ├── tests/                   # offlineVerifier.test.mjs, sprint4BilingualAndQr.test.mjs
    └── src/
        ├── components/          # MerkleTreeExplorer, QrScannerPanel, CryptographicAttackSimulator, etc.
        └── lib/                 # offlineVerifier, attackLab, attackEngine + *.test.ts
```

---

## Running Tests, Benchmarks & CLI Verifier

### Backend Tests (`pytest`)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe tests\benchmark_sprint5.py
.\.venv\Scripts\python.exe tests\benchmark_100k.py
.\.venv\Scripts\python.exe tests\pre_demo_healthcheck.py
```

### Frontend Tests & Build (`30 passed, 0 failed`)
```powershell
cd frontend
node --experimental-strip-types --test src/lib/trustAnchorPinning.test.ts tests/offlineVerifier.test.mjs tests/sprint4BilingualAndQr.test.mjs tests/sampleBundles.test.mjs src/lib/offlineVerifier.test.ts src/lib/attackLab.test.ts src/lib/attackEngine.test.ts
npm run build
```

---

## Online, Offline & CLI Verification Guide

- **Online Citizen Verification (`/verify`):** Enter a record number (e.g., `BTL-2026-000009`) or open a citizen QR link (`/verify?record=...&token=...`), then click **Verify Authenticity**. Optionally click **Generate Verified Certificate** for a printable A4 certificate with QR code.
- **Offline Proof-Bundle Verification (`/verify`):** Download `.btl-proof.json` (`GET /api/v1/records/{id}/proof-bundle?token=...` as a citizen, or as an authenticated same-department officer), switch to **Verify Offline (In-Browser)**, pin or paste trusted Authority/Witness public keys, and verify locally via WebCrypto without contacting the backend.

### Expanded Security Attack Arena & 1,000-Case Engine (`/auditor`)

The Auditor Dashboard (`/auditor`) includes a strictly **read-only, non-destructive** adversarial suite (`frontend/src/components/CryptographicAttackSimulator.tsx`, `frontend/src/lib/attackLab.ts`, `frontend/src/lib/attackEngine.ts`). **Important:** All simulations run in browser memory (`DRY-RUN ONLY`) and do **not** perform live destructive attacks against production databases or Witness checkpoints:

- **3 Original Dry-Run Scenarios (`LIVE VERIFIED`):**
  1. **Record Data Tampering:** Mutates an in-memory copy of a verified record and computes its WebCrypto SHA-256 digest, returning `INVALID — HASH_TAMPERING_DETECTED`.
  2. **Split-View / Fork Dry Run:** Runs an `Authority-Side Split-View Dry Run (Simulated 409 Fork Check)` via `POST /api/v1/audit/consistency/verify` (actual Witness `409 Conflict` is enforced on checkpoint submission).
  3. **Nonce Replay Attack:** Demonstrates `WitnessUsedNonce` rejection of a reused `X-BTL-Nonce`.
- **8 In-Memory WebCrypto Attack Lab Scenarios (`LIVE VERIFIED` — Baseline `VALID 8/8` vs. Attacked `INVALID`):**
  1. **Merkle Sibling Hash Tampering** (`merkle` fail)
  2. **Checkpoint / Merkle Root Mismatch** (`merkle`, `checkpoint_sig`, `witness_sig` fail)
  3. **Proof Bundle Metadata Tampering** (`bundle_consistency` fail on `record_number`)
  4. **Invalid / Malformed Merkle Inclusion Proof** (`merkle` fail on RFC 9162 bit-path ordering)
  5. **Authority Ed25519 Signature Forgery** (`record_sig` fail)
  6. **Witness Receipt Signature Forgery** (`witness_sig` fail)
  7. **Truncated Merkle Inclusion Proof** (`merkle` fail: incomplete proof `sn != 0`)
  8. **Cross-Field `tree_size` / `checkpoint_seq` Spoofing** (`bundle_consistency`, `witness_sig` fail)
- **1,000-Case Randomized Attack Engine (`LIVE VERIFIED` on `/auditor`):**
  - Seeded Mulberry32 PRNG (`seed=2027`) executing `200` clean controls and `800` randomized synthetic attacks across 7 mutation classes through `offlineVerifier.ts` in `25`-case async batches.
  - **Live Render Execution (`2,126 ms`):** `TP = 800`, `TN = 200`, `FP = 0`, `FN = 0` (**`100%` Detection Rate**, **`100%` Specificity**).
  - *Caveat:* This is one deterministic synthetic test run over 7 modeled attack classes, not a universal cryptographic or production security guarantee.

### Standalone Offline CLI Verifier (`backend/scripts/verify_cli.py`)
```powershell
cd backend
.\.venv\Scripts\python.exe scripts\verify_cli.py path\to\record.btl-proof.json --authority-pub-key <AUTHORITY_PUBLIC_KEY> --witness-pub-key <WITNESS_PUBLIC_KEY>
```
- Replace `path\to\record.btl-proof.json`, `<AUTHORITY_PUBLIC_KEY>`, and `<WITNESS_PUBLIC_KEY>` with your actual downloaded `.btl-proof.json` file path and Ed25519 hex public keys.
- `--authority-pub-key` and `--witness-pub-key` are optional (falls back to keys embedded in the bundle with a `[WARN]` notice if omitted).
- Independently verifies 5 checks and exits `0` (`VALID`) or `1` (`INVALID`):
  1. **SHA-256 Salted Canonical Commitment**
  2. **Ed25519 Authority Signature** (record + checkpoint)
  3. **RFC 9162 Merkle Inclusion Proof**
  4. **Independent Witness Receipt Ed25519 Signature**
  5. **Bundle Metadata Consistency** (cross-validates `record_number`, `log_index`, `version`, `tree_size`, `log_id`, and `checkpoint_seq`)

---

## Measured Benchmark Results (Local Workstation — Synthetic Only)

> **Scope Note:** All benchmarks below were executed locally against isolated SQLite or synthetic in-memory data—**never** as a production load test against Render or Neon PostgreSQL.

- **100,000-Record RFC 9162 Merkle Benchmark (`backend/tests/benchmark_100k.py`, `CODE VERIFIED`):**
  - **100,000-Leaf Tree Construction:** `981.203 ms` (`50,000` leaves: `516.877 ms`)
  - **Inclusion Proof Generation (`n=50`):** `954.0566 ms` median (`1042.1137 ms` p95)
  - **Inclusion Proof Verification (`n=50`):** `0.1241 ms` median (`0.2158 ms` p95; `13–17` steps, `1,607` bytes median JSON)
  - **Consistency Proof (`50,000 → 100,000`):** `899.4 ms` generation, `0.1892 ms` median verification (`n=25`, `14` nodes, `939` bytes)
  - **Peak Memory (`tracemalloc`):** `19.517 MB`
- **Sprint 5 API & Crypto Microbenchmark (`backend/tests/benchmark_sprint5.py`):**
  - **Merkle Inclusion Proof Verification (64 leaves, `n=100`):** `0.020 ms` median (`0.021 ms` p95)
  - **Checkpoint + Witness Receipt Ed25519 Verify (`n=100`):** `0.695 ms` median (`1.039 ms` p95)
  - **Record Verification (`POST /api/v1/verify`):** `6.911 ms` median in-process (`n=30`); `19.911 ms` median live HTTP (`n=15`)
  - **Proof Bundle Export (`GET .../proof-bundle`):** `64.687 ms` median in-process (`n=30`); `76.140 ms` median live HTTP (`n=15`)
  - **Concurrent Record Listing (`GET /api/v1/records`, 8 workers, `n=40`):** `38.407 ms` median (`139.132 ms` p95)

---

## Hackathon & Release Documentation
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
1. **Single Witness Deployment:** The current prototype uses **one** separately deployed Independent Witness (`btl-witness`) rather than a multi-witness quorum across independent organizations.
2. **Authority-Boundary Monitor:** The background integrity monitor (`monitor_alerts`) runs within the Authority service and database boundary rather than as an external third-party monitor node.
3. **Integrity vs. Factual Truth:** Cryptographic verification proves record integrity, inclusion, and append-only consistency since issuance—it does **not** verify the factual accuracy of the originally submitted source information.
4. **Offline Freshness & Reload Caveat:** Offline verification cannot determine whether a newer amendment or revocation was issued after the trusted checkpoint embedded in the `.btl-proof.json` bundle. Additionally, `/verify` has no Service Worker, so reloading the page while disconnected is not supported (the page and pinned trust anchors must be loaded before disconnecting).
5. **Synthetic 100K Benchmark Scope:** The 100K-record Merkle benchmark (`backend/tests/benchmark_100k.py`) is a **local synthetic in-memory benchmark**, not a production database or HTTP load test.
6. **Synthetic 1,000-Case Attack Engine Scope:** The 1,000-case attack result (`seed=2027`, `200` clean controls / `800` attacks) applies strictly to the specified deterministic synthetic test suite and is not a universal security guarantee.
7. **Docker Compose Not Executed Locally:** `docker-compose.yml` is provided, but containerized startup was not tested on the reference Windows workstation because Docker Desktop / WSL 2 were unavailable.
8. **External KMS/HSM & Departmental SSO:** `KeyProvider` and local scrypt RBAC are implemented for the prototype; government production pilots require external KMS/HSM custody, e-Pramaan / departmental OIDC, and an independent third-party security audit.

> **Additional Reference Docs:** See [docs/TRUST_ANCHORS_AND_KEY_ROTATION.md](docs/TRUST_ANCHORS_AND_KEY_ROTATION.md) for audited production public trust anchors & key rotation procedures, and [docs/samples/README.md](docs/samples/README.md) for ready-to-use synthetic valid/tampered `.btl-proof.json` demo bundles.
