# Backdating Discrepancy Detection Design (`claimed_issue_date`)

## 1. Objective
Detect suspicious discrepancies where a government record's claimed issuance date (`claimed_issue_date`) precedes the date it was actually anchored into the transparency log, without falsely invalidating legacy records or equating delayed submission with fraud.

## 2. Schema & Migration
- **Model (`backend/app/models/record.py`):** `GovernmentRecord.claimed_issue_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)`
- **Alembic Migration (`backend/alembic/versions/0004_add_claimed_issue_date.py`):** Adds nullable `claimed_issue_date` (`sa.Date()`) to `government_records`.
- **SQLite Additive Guard (`backend/app/core/database.py`):** `ensure_sqlite_additive_columns` safely adds `claimed_issue_date` on pre-existing local SQLite databases if missing.

## 3. Backward-Compatible Cryptographic Commitment
- `canonical_record_payload(...)` in `backend/app/services/crypto.py` includes `"claimed_issue_date": "YYYY-MM-DD"` **only when supplied**.
- Existing records created with `claimed_issue_date=None` omit the key completely, preserving their exact historical SHA-256 `document_hash`, Ed25519 signature, and Merkle root.
- Any record issued with `claimed_issue_date` commits to it cryptographically across backend, `backend/scripts/verify_cli.py`, and `frontend/src/lib/offlineVerifier.ts`; post-issuance tampering triggers `HASH_TAMPERING_DETECTED`.

## 4. Discrepancy Evaluation Policy (`evaluate_backdating_discrepancy`)
- **Strongest Anchor:** Earliest `SignedCheckpoint` covering `record.log_index` (`tree_size > log_index`, ascending `checkpoint_seq`), converted from UTC to `BACKDATING_TIMEZONE` (default `Asia/Kolkata`).
- **Fallback Anchor:** If no checkpoint covers the record yet, falls back to `record.created_at` and explicitly marks `timestamp_source = "server_created_at (weaker: not yet checkpointed)"`.
- **Tolerance:** Configurable via `BACKDATING_TOLERANCE_DAYS` (default `1` day).
- **Alert (`CLAIMED_ISSUE_DATE_PRECEDES_LOG_DATE`):**
  - Severity: `MEDIUM` (suspicious discrepancy requiring review; does not flip cryptographic `integrity_status` to `COMPROMISED` and does not automatically label the record fraud).
  - If `claimed_issue_date` is omitted (`None`), `date_verification_status` is reported as `NOT_PERFORMED`.
