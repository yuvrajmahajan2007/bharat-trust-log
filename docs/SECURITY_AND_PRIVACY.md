# Security and Privacy Design

> **Prototype Notice:** Bharat Trust Log is a proof-of-concept demonstration. It has not undergone formal government security accreditation or statutory privacy audit.

## Cryptographic Primitives (Accessible Overview)

- **SHA-256 (Tamper-Evident Fingerprint):** Every record's fields are serialized in a deterministic order and hashed with SHA-256. Changing even a single character alters the hash completely.
- **Ed25519 (Digital Signature):** The Authority signs each record hash and checkpoint using its Ed25519 private key. Anyone with the Authority's public key can verify authenticity. The Witness uses a separate Ed25519 keypair to sign acceptance receipts.
- **Merkle Tree (Compact Proof of Inclusion):** Record hashes are organized as leaves of a binary Merkle Tree (`0x00` leaf prefix, `0x01` node prefix) so citizens can verify that a record is included in the current log root.

## Integrity vs. Factual Truth

Cryptographic verification proves **data integrity and origin**—that a record was signed by the Authority key and has not been altered since anchoring. It does **not** independently verify the factual truth of the underlying claims made by the issuing officer.

## Privacy & Data Minimization

- **Synthetic Data Only:** The prototype uses strictly synthetic names and demonstration records—no real citizen Aadhaar, PAN, phone numbers, or personal data are stored.
- **No Secrets Exposed:** Private Ed25519 keys and `WITNESS_SHARED_SECRET` are stored only in backend environment variables / local dev key files and are never returned in API responses or frontend bundles.
- **Transport Security:** Non-local production witness URLs require HTTPS, and service-to-service requests use HMAC-SHA256 signatures with a 300-second timestamp window and one-time nonce replay protection.
