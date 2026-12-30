# Vercel & Render Deployment Checklist — Bharat Trust Log

> **Prototype Notice:** Synthetic demonstration data only. Never expose private signing keys, `WITNESS_SHARED_SECRET`, or database credentials in frontend environment variables or source control.

---

## 1. Vercel (Frontend — `frontend/`)

- **Root Directory:** `frontend`
- **Framework Preset:** Next.js (`frontend/vercel.json` specifies `"framework": "nextjs"`)
- **Build Command:** `npm run build`
- **Output Directory:** `.next` (default Next.js)

### Required Vercel Environment Variable
| Key | Value | Notes |
| :--- | :--- | :--- |
| `NEXT_PUBLIC_API_URL` | `https://<your-render-authority-service>.onrender.com/api/v1` | Must end with `/api/v1` and use `https://`. In production, `frontend/src/lib/api.ts` refuses to fall back to `localhost` and throws a clear error if unset. |

*(Example from current Render deployment: `https://btl-api-bco2.onrender.com/api/v1`)*

---

## 2. Render — Independent Witness (`btl-witness`)

- **Root Directory:** `backend`
- **Runtime:** Python `3.11.9`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn witness.app:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/health`

### Required Render Environment Variables (`btl-witness`)
| Key | Value / Source | Notes |
| :--- | :--- | :--- |
| `WITNESS_ENV` | `staging` (or `production` with mTLS proxy) | In `staging`, Render HTTPS proxy works with HMAC-SHA256 + persistent DB nonces (`WitnessUsedNonce`). |
| `WITNESS_MTLS_REQUIRED` | `false` | Set `true` only behind an mTLS-terminating reverse proxy. |
| `WITNESS_DATABASE_URL` | `postgresql+psycopg2://...` | Separate PostgreSQL 16 database (never shared with Authority). |
| `WITNESS_ED25519_PRIVATE_KEY_HEX` | 64-char hex (32-byte raw Ed25519 private key) | Distinct from Authority keypair. |
| `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` | 64-char hex (Authority Ed25519 public key) | Public key only. |
| `WITNESS_SHARED_SECRET` | 64-char random hex | Must match `btl-api`. Required (fails closed if unset). |

---

## 3. Render — Authority API (`btl-api`)

- **Root Directory:** `backend`
- **Runtime:** Python `3.11.9`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/v1/health`

### Required Render Environment Variables (`btl-api`)
| Key | Value / Source | Notes |
| :--- | :--- | :--- |
| `APP_NAME` | `Bharat Trust Log API` | Display name |
| `APP_ENV` | `staging` | Avoids local HTTP dev fallbacks while allowing Render HTTPS proxy |
| `DEBUG` | `false` | Never expose stack traces |
| `DATABASE_URL` | `postgresql+psycopg2://...` | Persistent PostgreSQL 16 database (e.g., Neon) |
| `CORS_ORIGINS` | `["https://bharat-trust-log-eight.vercel.app","https://btl-web-cop4.onrender.com"]` | Explicit origins only (never `*` with `allow_credentials=True`) |
| `PUBLIC_VERIFY_BASE_URL` | `https://bharat-trust-log-eight.vercel.app/verify` | Used inside QR codes |
| `ED25519_PRIVATE_KEY_HEX` | 64-char hex | Authority signing private key |
| `ED25519_PUBLIC_KEY_HEX` | 64-char hex | Authority public key |
| `WITNESS_BASE_URL` | `https://btl-witness.onrender.com` | Must be `https://` |
| `WITNESS_PUBLIC_KEY_HEX` | 64-char hex | Witness public key (never Witness private key) |
| `WITNESS_SHARED_SECRET` | 64-char random hex | Must match `btl-witness` |
| `BACKDATING_TIMEZONE` | `Asia/Kolkata` | Optional (defaults to `Asia/Kolkata`) |
| `BACKDATING_TOLERANCE_DAYS` | `1` | Optional (defaults to `1` day) |

---

## 4. Verification Checklist After Deploy
1. `GET https://<btl-witness>/health` returns `{"status": "healthy"}`.
2. `GET https://<btl-api>/api/v1/health` returns `{"status": "healthy", "database": "connected"}`.
3. `GET https://<btl-api>/api/v1/audit/summary` shows `integrity_status: "HEALTHY"`, `witness_health: "ONLINE"`, `witness_receipt_verified: true`.
4. Vercel frontend loads `/` without `Authority API unreachable` and can sign in / verify records.
