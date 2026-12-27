# Security & Cryptography Audit — INCURSION 2027

**Date:** 2026-12-18  
**Test Baseline:** `74 passed, 1 skipped` (`test_postgresql_live_migration_and_write` skipped locally)

| Area | Current Implementation | Verified Strengths | Observed Weaknesses / Gaps |
| --- | --- | --- | --- |
| **SHA-256 Commitments** | `canonical_record_payload` + `sha256_hex` (`crypto.py`) | Deterministic `sort_keys=True`; detects field tampering (`HASH_TAMPERING_DETECTED`) | None in canonicalization; factual truth still out-of-band |
| **Ed25519 & Keys** | `LocalDevKeyProvider` + `KeyProvider` (`key_manager.py`) | Key rotation, historical verification, retired-key block, distinct Authority/Witness keys | Local JSON keystores in dev; `ExternalKmsHsmAdapter` is a stub (`SEC-05`) |
| **Merkle & RFC 9162** | Legacy padded + RFC 9162 `MTH`/`SUBPROOF` (`merkle.py`) | Exhaustive `0<=m<=n<=16` verified; `WitnessCheckpointRfc9162` pins prior roots | Legacy padded root remains primary on `SignedCheckpoint`; not independently audited (`SEC-03`) |
| **Witness & Rollback** | Separate `witness/app.py` + `WitnessDeliveryQueue` | Rejects lower `tree_size`, split-view, forks; persistent retry queue | Local demo runs both services on `127.0.0.1` SQLite (`SEC-02`) |
| **Auth, RBAC & Nonces** | `scrypt` + `AuthSession` + `WitnessUsedNonce` | Cross-tenant `403`, logout revocation `401`, atomic nonce replay `401`/`503` | No departmental SSO/OIDC (`SEC-01`); no login rate-limiting |
| **Privacy / PII** | `GovernmentRecord.recipient_name` (`records.py`) | Synthetic data only in demo | **Gap:** Unauthenticated `GET /api/v1/records` returns `recipient_name` in plaintext |
| **Offline Verification** | Server-side `POST /api/v1/verify` (`verify.py`) | Verifies hash, sig, chain link, Merkle proof, `superseded_by` | **Gap:** No client-side WebCrypto offline proof-bundle verifier yet |
| **TLS / mTLS & PG 16** | `mtls.py`, `alembic/`, `deploy/` | Local `ssl.SSLContext` & proxy secret tests pass (`9/9`) | `docker`/`psql`/`openssl` missing locally; live PG 16 & two-host mTLS unverified |
