# Safe Demo Reset and Recovery Guide

> **Prototype Notice:** Coordinated demo reset is strictly a **local development / demonstration** feature. It is disabled (`403 Forbidden`) in production (`APP_ENV=production`, `WITNESS_ENV=production`) and for any remote (non-local) Witness URL.

---

## 1. Why an Authority-Only Reset Triggers Rollback Protection

In a transparency log, the Witness enforces strict monotonicity per `log_id`:
- `checkpoint_seq` must increase (`new > latest`).
- `tree_size` must never shrink (`new >= latest`).

If the Authority database is cleared and re-seeded while `witness/witness.db` still holds prior checkpoints (e.g. `checkpoint_seq=9, tree_size=7`) under the same `log_id`, the Witness **correctly** rejects `checkpoint_seq=1, tree_size=6` with `409 Conflict` (`ROLLBACK_LOWER_TREE_SIZE`), and `GET /api/v1/audit/summary` reports `ROLLBACK_DETECTED` (`COMPROMISED`).

---

## 2. Chosen Design: Local-Only Demo Trust Epoch (`log_id` Rotation)

Rather than erasing Witness history or weakening monotonic checks, `POST /api/v1/demo/reset` coordinates a **new local demo trust epoch** (`bharat-trust-log-demo-<timestamp>`):

1. **Guards:** Refuses (`403`) if `APP_ENV == "production"`, `WITNESS_ENV == "production"`, or `WITNESS_BASE_URL` is non-local. Requires `{"confirm": "RESET_DEMO_DATA"}`.
2. **Fail-Closed Witness Coordination:** Authority calls `POST /witness/demo-epoch` (HMAC-authenticated). If Witness is unreachable or rejects, Authority aborts (`503`) without modifying the Authority database.
3. **Evidence Preservation:** Witness **never deletes** any existing `witnessed_checkpoints` or `witness_alerts`; it writes a JSON backup to `backend/witness/backups/witness_backup_<timestamp>.json` and records an `INFO` `DEMO_EPOCH_STARTED` alert.
4. **Authority Backup & Re-Seed:** Authority writes a JSON backup to `backend/backups/demo_backup_<timestamp>.json`, clears Authority tables, updates `authority_log_state.active_log_id`, and seeds the 6 baseline synthetic records.

---

## 3. Operator Procedure (Before, During, After Reset)

- **Before Reset:** Confirm both local Authority (`8000`) and local Witness (`8001`) are running.
- **During Reset:** On `http://localhost:3000/auditor`, click **Reset Demo Dataset** → **Confirm Backup & Reset**. Note the new `log_id` and both backup file paths shown in the confirmation banner.
- **After Reset:** Click **Issue & Witness Checkpoint** on `/auditor` to anchor the first checkpoint under the new `log_id` and confirm `RECEIPT VERIFIED` and `HEALTHY`.
