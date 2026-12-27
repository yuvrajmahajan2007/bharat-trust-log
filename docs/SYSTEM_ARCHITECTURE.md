# System Architecture

> **Prototype Notice:** This architecture diagram accurately reflects the current Bharat Trust Log prototype implementation. It is not a production government deployment.

## Architecture Diagram

```text
   Citizen             Department Officer             Auditor
      |                        |                         |
      +------------------------+-------------------------+
                               |
                               v
                 Next.js Frontend (EN / HI UI)
                 (Home, Department, Verify,
                  Auditor, History, About)
                               |
                               v
                 FastAPI Authority Backend
                               |
                               v
             PostgreSQL / SQLite Record Store
         (government_records, signed_checkpoints,
          witness_delivery_queue, audit_events)
                               |
                               v
          SHA-256 + Ed25519 + Merkle Tree Engine
         (Canonical Hashing, Chain Links, Proofs,
          Full-Log Integrity Scanner & Alerts)
                               |
                               v
            Signed Checkpoint & Persistent Queue
          (witness_delivery_queue + Exponential
           Backoff Retry Worker, Strict Ordering)
                               |
               [HTTPS + HMAC-SHA256 + Nonce Auth]
                               |
                               v
                  Remote Witness Service
          (Separate Ed25519 Keypair, Verifies Authority
           Key & Signs Acceptance Receipts, Replay Guard)
                               |
                               v
               Independent Witness Database
         (witnessed_checkpoints, witness_alerts)
```

## Component Summary

- **Frontend (`frontend/`):** Next.js App Router, TypeScript, Tailwind CSS with English and Hindi (`EN | हिन्दी`) language support.
- **Authority Backend (`backend/app/`):** FastAPI + SQLAlchemy service managing record issuance, verification, QR generation, full-log integrity scanning, signed checkpoints, and the persistent `witness_delivery_queue`.
- **Independent Witness (`backend/witness/`):** Separate FastAPI service with its own database (`witness.db` / PostgreSQL), its own Ed25519 keypair, trusted authority public key verification, HMAC-SHA256 + nonce replay protection, and signed acceptance receipts.
- **Audit & Alerts:** `GET /api/v1/audit/summary` combines full-log integrity checks (`HASH_TAMPERING_DETECTED`, `SEQUENCE_GAP_OR_REORDER`, `CHAIN_LINK_MISMATCH`, `INVALID_ED25519_SIGNATURE`) with witness rollback/fork checks (`ROLLBACK_DETECTED`, `SPLIT_VIEW_OR_FORK_DETECTED`, `WITNESS_RECEIPT_INVALID`).
