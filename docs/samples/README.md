# Synthetic Proof Bundle Samples — Judge Demo Guide

This folder contains **synthetic, non-production** `.btl-proof.json` bundles generated purely in memory for demonstrating Bharat Trust Log's client-side WebCrypto offline verification without touching production records, real holder tokens, or personal information (PII).

## Files

| File | Scenario | Expected Verdict | Expected Failing Check |
|---|---|---|---|
| `synthetic_valid.btl-proof.json` | Untouched synthetic baseline (3-leaf RFC 9162 tree) | `VALID` | None (all 8 checks `PASS`) |
| `synthetic_tampered_payload.btl-proof.json` | Modified `canonical_payload.summary` | `INVALID` | `sha256` (`FAIL`) |
| `synthetic_tampered_authority_sig.btl-proof.json` | Corrupted Authority Ed25519 `signature_hex` | `INVALID` | `record_sig` (`FAIL`) |
| `synthetic_tampered_witness_sig.btl-proof.json` | Corrupted Witness `witness_receipt.witness_signature_hex` | `INVALID` | `witness_sig` (`FAIL`) |
| `synthetic_trust_anchors.json` | Synthetic Ed25519 **public keys only** matching the samples above | — | — |

## How to Demonstrate on `/verify` (Offline Verifier)

1. Open `/verify` in the browser and scroll to **Verify Offline (In-Browser)**.
2. Copy `trustedAuthorityPubHex` and `trustedWitnessPubHex` from `docs/samples/synthetic_trust_anchors.json` into the **Trusted Authority Public Key** and **Trusted Witness Public Key** inputs. *(These are synthetic public keys corresponding to the synthetic samples—never private keys.)*
3. Upload or paste `docs/samples/synthetic_valid.btl-proof.json` → click **Verify Proof Bundle Offline** → confirm **`VALID`** (`8/8` checks `PASS`).
4. Repeat with any of the three `synthetic_tampered_*.btl-proof.json` files → confirm **`INVALID`** with the exact failing check (`sha256`, `record_sig`, or `witness_sig`) highlighted.
5. **Re-pin Live Keys Afterward:** If you return to verifying real records from the live server, click **Pin Live Node Keys** to restore the production Authority and Witness public keys.
