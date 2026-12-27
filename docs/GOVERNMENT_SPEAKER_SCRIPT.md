# Bharat Trust Log — Government Speaker Script

> **Speaker Note:** Maintain a clear, factual tone throughout. State upfront that this is an independently developed prototype using synthetic data only.

---

### Opening & Slide 1 (Title & Prototype Disclaimer)
"Good morning/afternoon. Today we are presenting **Bharat Trust Log**, an independently developed technical prototype exploring common trust and verification infrastructure for public records. Before we begin, I want to be completely transparent: this is a local proof-of-concept using strictly synthetic data. It is not officially approved, certified, or integrated with any government department, and it is not ready for production or real citizen data."

### Slide 2 (The Problem)
"Across public administration, citizens, banks, and departments rely on certificates, land extracts, licences, and RTI replies. In conventional database portals, if an authorized account or compromised system edits or deletes a historical row, there is often no external cryptographic proof that anything changed—and citizens holding an older copy cannot easily tell if a record was amended or revoked."

### Slide 3 (Proposed Solution)
"Bharat Trust Log applies an append-only transparency log model—similar to Certificate Transparency used on the web, and **not** a public cryptocurrency blockchain. Every record is canonically hashed, digitally signed, linked into a Merkle Tree, and checkpointed by a separate Witness service."

### Slide 4 (Prototype Architecture)
"On screen is the implemented prototype architecture: a bilingual English-and-Hindi Next.js frontend talking to a FastAPI Authority backend, which stores records and a persistent delivery queue, and communicates over HMAC-authenticated requests with a separate Witness service that maintains its own database and signing key."

### Slide 5 (Cryptographic Commitment)
"When a record is issued, its fields—along with its sequence index and the previous record's hash—are serialized deterministically and hashed with SHA-256. The Authority signs that hash with its Ed25519 key and appends it to a Merkle Tree."

### Slide 6 (Live Demo — Issuance & QR)
"Let's look at the Department Dashboard. Here an officer issues a synthetic certificate. Immediately, the backend assigns a sequential `BTL-2026-...` identifier, computes the SHA-256 digest and Ed25519 signature, updates the Merkle Root, and generates a scannable QR code. Note that in this prototype, officer login is not yet enforced—that is a mandatory addition before any departmental pilot."

### Slide 7 (Live Demo — Citizen Verification)
"Now, switching to the Citizen Verification view—either by scanning the QR code or entering the Record Number—any verifier can independently check three things: the Ed25519 signature and hash, the Merkle inclusion proof, and the hash-chain link. Importantly, as shown in the Scope of Verification box, cryptography proves **integrity and origin**, not the factual truth of the underlying claims."

### Slide 8 (Live Demo — Linked Amendments & History)
"What if a mistake needs correction? Instead of overwriting the original record, the officer issues a linked `AMENDED` record referencing the original. When a citizen verifies the original record, the portal confirms its historical cryptographic validity **and** displays an amber Version Notice pointing directly to the newer amended version. On `/history`, the entire version chain is visible."

### Slide 9 (Live Demo — Auditor Dashboard)
"On the Auditor Dashboard, oversight teams see live System Health, the Authority and Witness Ed25519 key fingerprints, the Latest Authority Checkpoint, and the Latest Witnessed Checkpoint with `RECEIPT VERIFIED`. If anyone alters a record directly in the database or deletes a row, the full-log scanner flags `HASH_TAMPERING_DETECTED`, `SEQUENCE_GAP_OR_REORDER`, or `ROLLBACK_DETECTED`."

### Slide 10 (Resilience & Safe Demo Reset)
"If the Witness service goes offline, the Authority does not falsely mark checkpoints as witnessed. Instead, it queues them in a persistent retry queue with exponential backoff and delivers them in strict sequence order once the Witness recovers. For local demos, resetting the dataset rotates to a new demo `log_id` while backing up both databases and preserving all prior Witness history."

### Slide 11 (Security Safeguards & Honest Limitations)
"To be candid about where the prototype stands: we have passed 32 automated backend tests and a full browser rehearsal, which earns a **GO** for a supervised local synthetic-data demo. However, it is a **NO-GO** for production or real data until we add officer authentication, deploy Authority and Witness on separate hosts with PostgreSQL and HTTPS, move keys into KMS/HSM, and replace the in-memory nonce cache with Redis."

### Slide 12 (Multi-Department Vision)
"Looking ahead—and this is a **proposed future architecture**, not implemented today—this model can scale across Revenue & Land, Municipal, Transport, Education, Health, Food & Civil Supplies, Home & Police, and Public Works. Crucially, we do **not** propose a single shared database of personal data: each department keeps its own isolated database and signing key, anchoring only hashes and minimal public metadata to a common verification interface, with cross-department checks allowed only when explicitly authorized."

### Slide 13 (Phased Adoption Roadmap & Pilot Proposal)
"We recommend a cautious three-stage path: first, a two-host synthetic-data sandbox; second, security hardening with officer SSO/mTLS and KMS; and third, a limited non-PII public-order pilot after formal legal and security sign-off."

### Slide 14 & Closing
"Thank you. We welcome your technical questions and feedback on whether a single-department, synthetic-data sandbox pilot would be valuable to explore next."
