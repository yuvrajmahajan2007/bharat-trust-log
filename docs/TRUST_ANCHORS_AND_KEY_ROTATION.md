# Production Trust Anchors, Runtime Pinning & Key Rotation

This document records the read-only audit of Bharat Trust Log's production Ed25519 public keys, runtime browser trust-anchor pinning model, key-change warning behavior, and key rotation considerations.

> **Security Note:** This document contains **public keys and SHA-256 key fingerprints only**. Private keys, HMAC shared secrets, and credentials are never embedded in source code or documentation. Existing production Authority and Witness keys remain unchanged.

---

## 1. Audited Production Public Keys (Read-Only Snapshot)

Observed from the live production endpoints (`https://btl-api-bco2.onrender.com/api/v1/audit/summary` and `https://btl-witness.onrender.com/health`):

| Component | Key Role | Ed25519 Public Key (Hex) | Key Fingerprint |
|---|---|---|---|
| **Authority Log (`btl-api-bco2`)** | Record & Checkpoint Signing | `fd955d99eeffdd952760074a28a7097d745c77fdb77c07bf687fd024467b198e` | `b1821117:b1110a60:08a1d002:c969a033` |
| **Independent Witness (`btl-witness`)** | Checkpoint Receipt Co-Signing | `6af0aa49a2a004b215a95584fce060a1ffc7bfd93deb5620073d650cf5036ace` | `b4c5ca1c:b42ffc29:ffb1cbf3:28f5c896` |

---

## 2. Runtime Trust Model & Redeployment Stability

1. **Authority Service (`backend/app/services/crypto.py`):**
   - Reads `ED25519_PRIVATE_KEY_HEX` and `ED25519_PUBLIC_KEY_HEX` from environment variables in production.
   - Only falls back to local dev key files when running in local development mode.
   - Online verification (`POST /api/v1/verify`) currently uses **only the single active Authority public key** (`get_public_key_hex()`). Historical online key-epoch support is **not** implemented.

2. **Independent Witness Service (`backend/witness/crypto.py`):**
   - Reads `WITNESS_ED25519_PRIVATE_KEY_HEX` and `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` from environment variables.
   - Verifies every submitted checkpoint against `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` before issuing a signed Witness receipt.
   - Current deployment uses one separately deployed Witness (`btl-witness`), not a multi-witness quorum.

3. **Frontend Offline Verifier (`frontend/src/app/verify/page.tsx` & `frontend/src/lib/offlineVerifier.ts`):**
   - The current trust model is **runtime browser `localStorage` pinning / Trust On First Use (TOFU)**—**not** frontend build-pinned keys. No production public keys are embedded in the frontend build.
   - Clicking **Pin Live Node Keys** retrieves **both** the Authority public key (`public_key_hex`) and the Witness public key (`latest_witnessed_checkpoint.witness_public_key_hex`) from the Authority API's `GET /api/v1/audit/summary` endpoint and stores them in `localStorage` (`btl_trusted_authority_pub`, `btl_trusted_witness_pub`).
   - The Witness key is **not** independently fetched from the Witness service during this action, and first-time pinning does **not** independently authenticate the fetched keys.
   - `verifyProofBundleOffline(rawJson, { trustedAuthorityPubHex, trustedWitnessPubHex })` validates signatures strictly against the caller-supplied trust anchors and refuses to mark a bundle `VALID` if trust anchors are empty or mismatched.

4. **Key-Change Warning Flow & Limitations (`frontend/src/lib/trustAnchorPinning.ts`):**
   - Before saving newly fetched keys, **Pin Live Node Keys** reads existing locally trusted keys from `localStorage` and compares Authority and Witness keys independently.
   - Missing or malformed keys (non-64-character hex) are safely rejected; empty keys are never treated as trusted.
   - If both existing keys match the fetched keys, no warning is shown and no rewrite occurs.
   - If either previously pinned key differs, the UI **does not silently overwrite** existing keys. It opens a confirmation dialog showing which key(s) changed (Authority, Witness, or both), the existing SHA-256 fingerprint, the newly fetched SHA-256 fingerprint, and the explicit warning:
     > *"Confirming replacement trusts the key returned by the Authority API. It does NOT independently authenticate that key."*
   - Choosing **KEEP EXISTING TRUSTED KEYS** preserves the existing `localStorage` values unchanged; choosing **CONFIRM KEY REPLACEMENT** updates only the changed/new key(s).
   - **Limitation:** Because both keys come from `GET /api/v1/audit/summary` over HTTPS, users requiring stronger assurance should still compare the displayed fingerprints out-of-band before confirming.

5. **Stability Across Normal Redeployments:**
   - Because Authority (`btl-api`) and Witness (`btl-witness`) load their Ed25519 keys from Render environment variables rather than container-local files, normal frontend and backend redeployments preserve the exact same public keys and fingerprints as long as those environment variables are unchanged.

---

## 3. Key Rotation & Historical Proof Compatibility

- **Archived Offline & CLI Verification:** Historical `.btl-proof.json` bundles signed under a prior key can still be verified offline in `/verify` or via `backend/scripts/verify_cli.py` by **manually supplying the historical public keys** (`--authority-pub-key` / `--witness-pub-key` or pasting them into `/verify`).
- **Online Verification Limitation:** Because `POST /api/v1/verify` and `backend/witness/crypto.py` only check a single active Authority public key (historical online key-epoch support is **not** implemented), rotating the production Authority key without adding epoch support would break online verification of previously issued database records.
- **Future Recommendation (Not Yet Implemented):** Dual-key / grace-period verification and an online historical key-epoch registry are future recommendations to implement **before** any production key rotation—not existing features.
