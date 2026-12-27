# Problem Statement

> **Prototype Notice:** This document describes the problem space addressed by the Bharat Trust Log proof-of-concept. It does not claim official government adoption or legal certification.

## Challenges in Conventional Record Portals

1. **Silent Modification & Backdating:** In traditional relational databases, an authorized insider or compromised account can update or delete historical rows without leaving a cryptographically verifiable trace.
2. **Lack of Transparent Version History:** When a certificate, licence, or land record is amended or revoked, citizens and third-party verifiers often cannot tell whether they are holding an outdated version or whether the original record was silently replaced.
3. **Single-Point-of-Trust Verification:** Even when a portal signs a PDF, if the issuing server later truncates its own log or issues conflicting versions to different parties (split-view), there is no external checkpoint to expose the discrepancy.
4. **High Friction for Citizen & Auditor Verification:** Verifying the authenticity of a public record often requires manual departmental follow-up rather than instant cryptographic proof.

## How This Prototype Addresses These Challenges

- **Append-Only History:** Records are never updated or deleted in place; amendments and revocations are linked new entries (`parent_record_number`, `version`).
- **Tamper-Evident Cryptography:** Canonical SHA-256 hashing, hash chaining (`previous_hash`), Ed25519 signatures, and Merkle Tree inclusion proofs make any post-issuance alteration immediately detectable.
- **Externalized Checkpoints:** An independent Witness service stores signed Merkle Tree Heads in a separate database and signs acceptance receipts, exposing tail-truncation rollbacks and conflicting roots.
