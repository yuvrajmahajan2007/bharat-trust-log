# Phase 14 — Authentication & RBAC Report (`SEC-01`)

**Project:** Bharat Trust Log  
**Sprint:** Security Remediation Sprint 2 — Officer Authentication & RBAC (`SEC-01`)  
**Date:** 2026-12-18  
**SEC-01 Status:** **Implemented and Tested Locally (Local `scrypt` + Session RBAC)** — Departmental SSO/OIDC integration and production multi-tenancy remain future pilot requirements.

---

## 1. Privileged Endpoints Reviewed & Protected

| Endpoint | Required Role | Additional Boundary / Guard |
| --- | --- | --- |
| `POST /api/v1/records` | `ISSUING_OFFICER` | `payload.department == current_user.department` (+ `parent.department` check for `AMENDED`/`REVOKED`) |
| `GET /api/v1/records/department/protected` | `ISSUING_OFFICER` or `DEPARTMENT_ADMIN` | Rejects cross-tenant `?department=` queries (`403`) |
| `GET / POST / PATCH /api/v1/users` | `DEPARTMENT_ADMIN` | Strictly scoped to `current_user.department` (`403` cross-tenant denial) |
| `POST /api/v1/checkpoints/sync` & `/retry` | `AUDITOR` or `DEPARTMENT_ADMIN` | Witness transport continues to use separate HMAC-SHA256 + persistent nonce auth |
| `POST /api/v1/demo/reset` | `DEPARTMENT_ADMIN` | Also requires `APP_ENV != "production"`, local Witness host, `confirm == "RESET_DEMO_DATA"`, and Witness reachability |
| `POST /api/v1/verify`, `GET /api/v1/health` | Public | Public verification remains accessible without exposing private keys or secrets |

---

## 2. Authentication & RBAC Implementation
- **Models ([user.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/models/user.py)):** `User` (`scrypt` salted password hash, `department`, `role`, `is_active`) and `AuthSession` (SHA-256 of opaque 32-byte random token, 30-min `AUTH_SESSION_TTL_MINUTES`, `revoked_at`).
- **Service ([auth.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/auth.py)):** `hash_password`, `verify_password`, `create_session`, `resolve_session_user`, `revoke_session`, `get_current_user`, `require_roles`.
- **Routes ([auth.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/auth.py), [users.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/users.py)):** `POST /auth/login` (sets `HttpOnly`, `SameSite=Lax` cookie + returns Bearer token), `POST /auth/logout` (revokes session), `GET /auth/me`, and tenant-scoped `/users` CRUD.
- **Frontend ([auth.tsx](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/frontend/src/lib/auth.tsx), [login/page.tsx](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/frontend/src/app/login/page.tsx)):** Uses `credentials: "include"` (`HttpOnly` cookie; zero secrets in `localStorage`), role-aware UI on `/department` and `/auditor`, and `/login` page.

---

## 3. Test & Build Results
- **Backend `pytest` (`.\.venv\Scripts\python.exe -m pytest -v`):** **45 passed, 0 failed** in `25.14s` (isolated temporary databases), including all 7 tests in `tests/test_auth_and_rbac.py`.
- **Frontend `npm run build`:** **Exited 0**, all routes (`/`, `/about`, `/auditor`, `/department`, `/history`, `/login`, `/verify`) built cleanly.
- **Live Demo Preservation:** Live `bharat_trust_log.db` (`9` records) and `witness/witness.db` were preserved untouched.

---

## 4. Remaining Security Gaps
- Local username/password auth only (no departmental OIDC/SSO/e-Pramaan/mTLS yet).
- Production `NO-GO` remains in effect until `SEC-02`, `SEC-03`, `SEC-05`, `SEC-06`, PostgreSQL validation, and formal security/legal audits are completed.
