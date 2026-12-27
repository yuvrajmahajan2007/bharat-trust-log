# Demo & Judge Readiness Assessment — INCURSION 2027

**Date:** 2026-12-18  
**Live Demo Status:** `total_records=9`, `integrity_status="HEALTHY"`, `witness_health="ONLINE"`, `witness_receipt_verified=true`, `pending_queue_count=0`, `failed_queue_count=0`.

## 1. Strengths for Judges
- **Working End-to-End Stack:** Real FastAPI Authority (`8000`), separate FastAPI Witness (`8001`), Next.js 16 frontend (`3000`), real Ed25519 + SHA-256 + Merkle + QR codes.
- **Anti-Hype Honesty:** Explicitly distinguishes cryptographic integrity from factual truth and does not pretend to be a public blockchain.
- **Strong GovTech Narrative:** Linked `AMENDED`/`REVOKED` history with superseded-version warnings directly solves silent document tampering.

## 2. Judge Q&A Risks & Weak Spots Today
1. *"If your server is verifying the document, why do I need a Merkle tree?"* -> **Fixable in Tier 1:** Add **Offline Client-Side Proof Bundle Verification** in `/verify` using WebCrypto so the browser verifies Ed25519 + SHA-256 + Merkle inclusion **without trusting the server**.
2. *"Aren't you leaking citizen names on a public transparency log?"* -> **Fixable in Tier 1:** Mask/redact `recipient_name` on public endpoints while keeping full details for authorized department officers.
3. *"Show me the RFC 9162 consistency proof in the UI."* -> **Fixable in Tier 1:** Add an interactive RFC 9162 Consistency Inspector card on `/auditor`.
4. *"Is it deployed on PostgreSQL / two hosts?"* -> Answer honestly: local demo uses SQLite; PostgreSQL 16 + two-host Compose/Caddy mTLS + Alembic `0001`/`0002` are prepared and documented, awaiting external infrastructure.
