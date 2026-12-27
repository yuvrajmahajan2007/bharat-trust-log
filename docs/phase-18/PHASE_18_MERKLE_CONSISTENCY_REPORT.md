# Phase 18 — RFC 9162 Merkle Consistency Proofs Report (`SEC-03`)

**Project:** Bharat Trust Log  
**Sprint:** Security Remediation — RFC 9162 Merkle Consistency Proofs (`SEC-03`)  
**Date:** 2026-12-18  
**SEC-03 Status:** **Implemented & Locally Tested; Legacy Epoch Compatibility Preserved; Not Independently Audited**

---

## 1. Pre-Implementation Finding & Compatibility Design
- **Existing Merkle Construction (`merkle.py`):** Uses SHA-256 domain separation (`0x00 || leaf`, `0x01 || left || right`) with **odd-node duplication** (`compute_merkle_root`, `get_inclusion_proof`, `verify_inclusion_proof`). For non-power-of-two tree sizes (`n = 3, 5, 6, 7, 9, ...`), odd-node duplication produces a different root than RFC 9162's unbalanced binary Merkle Tree Hash (`MTH`).
- **Compatibility Decision:** Existing `compute_merkle_root`, record `merkle_root_at_issue`, `SignedCheckpoint.merkle_root`, and `get_inclusion_proof` / `verify_inclusion_proof` are **preserved unchanged** so existing signed records, inclusion proofs, and live demo checkpoints remain valid. RFC 9162 `MTH` (`compute_rfc9162_root`), `SUBPROOF` (`generate_rfc9162_consistency_proof`), and `verify_rfc9162_consistency_proof` were added alongside them, integrated into Witness `CheckpointSubmission` (`rfc9162_root`, `prior_tree_size`, `prior_rfc9162_root`, `consistency_proof`), Authority `retry_queue.py`, and `GET /api/v1/audit/consistency`.

---

## 2. Files Changed & Created
- [merkle.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/merkle.py) — Added `EMPTY_RFC9162_ROOT`, `compute_rfc9162_root()`, `generate_rfc9162_consistency_proof()`, and `verify_rfc9162_consistency_proof()`.
- [service.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/witness/service.py) — Added optional `rfc9162_root`, `prior_tree_size`, `prior_rfc9162_root`, and `consistency_proof` validation to `CheckpointSubmission` / `process_checkpoint_submission()` (`RFC9162_CONSISTENCY_VERIFIED` / `PREFIX_AND_RFC9162_VERIFIED`, `409` + `RFC9162_CONSISTENCY_PROOF_FAILED` alert on failure).
- [retry_queue.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/services/retry_queue.py) — Populates `rfc9162_root`, `prior_tree_size`, `prior_rfc9162_root`, and `consistency_proof` when delivering queued checkpoints with `leaf_hashes`.
- [audit.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/app/api/routes/audit.py) — Added `GET /api/v1/audit/consistency` for auditor proof generation and verification.
- [test_rfc9162_consistency.py](file:///C:/Users/yuvra/.gemini/antigravity/scratch/bharat-trust-log/backend/tests/test_rfc9162_consistency.py) — Added 6 test functions covering RFC 9162 reference vectors, exhaustive `0 <= m <= n <= 16` proofs, tampered/missing/extra/reordered/malformed proofs, forked histories, Witness compact `O(log N)` verification & `409` rejection, and `/api/v1/audit/consistency`.

---

## 3. Honest Status Distinction
- **Implemented & Locally Tested:** RFC 9162 `MTH` and `SUBPROOF` consistency generation/verification, Witness integration, and Auditor API endpoint tested locally in `tests/test_rfc9162_consistency.py`.
- **Not Independently Audited:** No external cryptographic audit has been performed.
- **Not Deployed Across Two Hosts:** `docker` and `psql` are not installed on this workstation; two-host deployment remains unverified.
- **Remaining Compatibility & Production Blockers:** Retiring legacy padded `compute_merkle_root` as the primary `SignedCheckpoint.merkle_root` requires starting a new `log_id` trust epoch; production remains **NO-GO** pending `SEC-02` (two-host), `SEC-05` (PostgreSQL + KMS/HSM), `SEC-06` (two-host PKI), and independent security/cryptographic audit.