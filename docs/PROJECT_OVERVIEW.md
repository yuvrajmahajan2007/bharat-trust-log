# Bharat Trust Log — Project Overview

> **Prototype Notice:** Bharat Trust Log is a **technical prototype and proof-of-concept** built for demonstration and evaluation. It is **not** officially approved, certified, or integrated with any government department or statutory registry. All records in this demonstration are synthetic.

## What Is Bharat Trust Log?

Bharat Trust Log is an append-only, cryptographically verifiable transparency log for public records—such as certificates, land mutation extracts, licences, and Right to Information (RTI) replies.

Instead of relying solely on mutable database tables where silent edits or deletions are difficult to detect, Bharat Trust Log anchors every issued record into a tamper-evident cryptographic chain and Merkle Tree, signed by the issuing authority and independently checkpointed by a separate Witness service.

## Key Capabilities Demonstrated

1. **Department Issuance & Linked Versioning:** Departments issue records with canonical **SHA-256** digests, **Ed25519** digital signatures, and scannable **QR codes**. Corrections (`AMENDED`) and cancellations (`REVOKED`) are appended as linked new versions rather than overwriting history.
2. **Citizen Document Verification:** Any citizen can verify a document by Record Number, SHA-256 hash, or QR code URL, inspecting the Ed25519 signature, hash-chain link, Merkle inclusion proof, and any newer linked versions.
3. **Public Auditor Console & Integrity Scanner:** Continuously validates sequence continuity, hash chains, canonical SHA-256 digests, Ed25519 signatures, and Merkle roots across the entire log.
4. **Independent Witness & Retry Queue:** A separate Witness service with its own Ed25519 identity and database verifies authority checkpoints, signs acceptance receipts, and detects log rollback or split-view forks.
