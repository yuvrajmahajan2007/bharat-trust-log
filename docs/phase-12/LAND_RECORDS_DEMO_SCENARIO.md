# Land Records Supervised Demonstration Scenario

> **Safety Rule:** Use **synthetic data only**. Perform tampering and reset tests in an **isolated test environment** (`pytest` or separate test DBs), never against valuable data.

---

## Pre-Demo Verification
- Authority (`127.0.0.1:8000`), Witness (`127.0.0.1:8001`), Frontend (`localhost:3000`) all running.
- `/auditor` shows `AUTHORITY ONLINE`, `CONNECTED`, `ONLINE`, `RECEIPT VERIFIED`.

---

## Step-by-Step Scenario

### 1. Synthetic Land-Record Issuance (`/department`)
- **Action:** Issue a synthetic `Land Record` (e.g., Title: `Synthetic Land Extract — Plot 505/A`, Department: `State Revenue & Land Records`, Category: `Land Record`, Issued By: `Taluka Office (Demo)`, Recipient: `Synthetic Holder (Demo)`).
- **Expected Observation:** `BTL-2026-...` assigned, SHA-256 + Ed25519 + Merkle Root displayed, PNG QR code rendered.
- **Success Criteria:** Record persists and QR image renders cleanly.

### 2. QR-Based Citizen Verification (`/verify`)
- **Action:** Click `Open Verification Page →` (or open QR URL `/verify?record=...&hash=...`).
- **Expected Observation:** `Document Verified` (`CRYPTOGRAPHICALLY VALID`), green checks for Signature & Hash, Merkle Inclusion Proof, Hash Chain Link, and `Scope of Verification` disclaimer.
- **Success Criteria:** All 3 cryptographic checks pass and disclaimer is visible.

### 3. Amendment & Superseded-Version Handling (`/department` → `/verify`)
- **Action:** Issue `AMENDED (Linked Correction)` referencing the Step 1 `BTL-2026-...`. Re-verify the original record on `/verify`.
- **Expected Observation:** Original record remains valid historically AND displays amber `Version Notice` linking to the newer `AMENDED` record.
- **Success Criteria:** Superseded notice and clickable link appear.

### 4. Historical Record Inspection (`/history`)
- **Action:** Filter `/history` by `Land Record` and inspect the `v1 (ISSUED)` and `v2 (AMENDED)` chain + QR modal.
- **Expected Observation:** Reverse-chronological chain with `Parent:` link.

### 5. Tampering Demonstration (Isolated Test Environment)
- **Action:** Show/run `.\.venv\Scripts\python.exe -m pytest tests/test_tampering_detection.py -v` (isolated temp DBs).
- **Expected Observation:** `5 passed` — direct DB edits trigger `HASH_TAMPERING_DETECTED`; middle deletion triggers `SEQUENCE_GAP_OR_REORDER` + `CHAIN_LINK_MISMATCH`; bad signature triggers `INVALID_ED25519_SIGNATURE`.

### 6. Checkpoint & Witness Verification (`/auditor`)
- **Action:** Click `Issue & Witness Checkpoint` on `/auditor`.
- **Expected Observation:** New `checkpoint_seq` issued, Witness accepts (`PREFIX_ROOT_VERIFIED`), `RECEIPT VERIFIED` badge shown.

### 7. Witness Outage & Recovery
- **Action:** Stop Witness (`port 8001`) → refresh `/auditor` (`UNREACHABLE`) → click `Issue & Witness Checkpoint` (queued as `RETRYING`, never marked `WITNESSED`) → restart Witness (`8001`) → click `Retry Pending Queue` (or wait ~5s).
- **Expected Observation:** Queued checkpoint transitions to `WITNESSED` in strict sequence order and `RECEIPT VERIFIED` returns.

### 8. Honest Limitation Explanation
- Explicitly state: no officer login yet (`SEC-01`), local same-host Witness (`SEC-02`), prefix proofs rather than RFC 9162 `SUBPROOF` (`SEC-03`), and verification proves integrity/origin rather than legal ownership.
