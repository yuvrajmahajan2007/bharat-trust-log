# Sprint 6 — 28 Difficult Judge Questions & Answers (INCURSION 2027)

Concise, technically accurate answers grounded strictly in the implemented Bharat Trust Log codebase.

---

### Architecture & Design

**Q1. Why didn't you use a blockchain for this?**  
A public blockchain adds consensus latency, gas/token complexity, and risks exposing citizen metadata globally. Government records already have a legal issuing authority; what's missing is **tamper-evident append-only proof** and **independent equivocation detection**. Certificate-Transparency-style Merkle logs (RFC 9162) + Ed25519 + an Independent Witness achieve that in sub-millisecond verification time (`0.020 ms` Merkle inclusion median) without mining or tokens.

**Q2. How is this different from a normal PostgreSQL audit table or PDF digital signature?**  
A signed PDF proves the issuer signed *that file*, and a database audit table can be rewritten by a compromised DBA. Bharat Trust Log binds every record into a global append-only Merkle Tree whose root is signed into monotonic checkpoints and counter-signed by an Independent Witness—so silent deletion, backdating, or history rewriting is mathematically detectable.

**Q3. How do SHA-256 and Ed25519 work together here?**  
First, the record payload is deterministically canonicalized (`sort_keys=True`, compact JSON) and hashed with **SHA-256** (`document_hash`), chained to `previous_hash`. Second, the Authority signs that `document_hash` using its **Ed25519** private key. SHA-256 guarantees byte-exact integrity; Ed25519 binds authenticity to the Authority's keypair.

**Q4. How do Merkle inclusion proofs establish membership?**  
Each record's `document_hash` is a leaf in the Merkle Tree. To prove record `i` is in a tree of `N` records, the API returns only the `O(log N)` sibling hashes along the path to the root. Recomputing hashes up the path must equal the signed checkpoint's `merkle_root`.

**Q5. What is RFC 9162 consistency, and why does your `/auditor` page inspect it?**  
Inclusion proves a record is in a tree; **consistency** (`SUBPROOF` in RFC 9162) proves a newer tree of size `N2` is a pure append-only extension of an older tree of size `N1` without modifying any earlier leaf. Our `/auditor` Consistency Inspector lets an auditor select two checkpoints and inspect every `SUBPROOF` hash transition.

**Q6. What happens if the Authority database administrator deletes the last 2 records (rollback attack)?**  
The Authority's tree size shrinks or its `checkpoint_seq` regresses. When it syncs with the Independent Witness, the Witness compares against its own independent `witness.db`, rejects the lower `tree_size` / `checkpoint_seq` with `409 Conflict`, and raises a high-severity rollback alert.

**Q7. What happens if the Authority shows Citizen A one tree and Citizen B a forked tree (split-view attack)?**  
The Independent Witness pins the Merkle root (and RFC 9162 root) for every witnessed `(log_id, checkpoint_seq, tree_size)`. Any conflicting root for the same size or non-consistent extension is rejected (`409 Conflict`), and citizens verifying offline check Witness receipts against pinned Witness trust anchors.

---

### Independent Witness & Resilience

**Q8. What does the Independent Witness actually contribute if it's a separate service?**  
It separates **record issuance** from **checkpoint custody**. The Witness has its own database (`witness.db`), its own Ed25519 keypair, and verifies Authority checkpoints using `TRUSTED_AUTHORITY_PUBLIC_KEY_HEX` before issuing a signed acceptance receipt (`witness_signature_hex`).

**Q9. Isn't your Witness running on localhost right now? Doesn't that break independence?**  
Yes—and we state that transparently! On a single demo laptop, localhost Witness is an architectural prototype, not organizational independence. In deployment, the Witness is configured via `WITNESS_BASE_URL` over HTTPS/mTLS on a separate host operated by an independent oversight body (e.g., CAG, NIC audit cell, or judiciary).

**Q10. What happens if the Independent Witness goes offline?**  
The Authority does **not** fake Witness acceptance. Checkpoints are persisted in `witness_delivery_queue` (`PENDING` / `RETRYING`), retried with exponential backoff, and delivered in strict `checkpoint_seq` order when the Witness recovers—while `witness_health` clearly displays `OFFLINE`/`UNREACHABLE`.

**Q11. How do you prevent replay attacks against the Witness checkpoint endpoint?**  
Authority-to-Witness requests use HMAC-SHA256 authentication with timestamp validation and a **persistent database-backed nonce store** (`WitnessUsedNonce`). Reusing a nonce—even concurrently or across Witness restarts—is rejected.

**Q12. Why does the live demo show 9 records while the latest witnessed checkpoint has `tree_size=7`?**  
Records 8 and 9 were added during an earlier acceptance rehearsal without triggering a new checkpoint sync, demonstrating that uncheckpointed tail records exist cleanly until the next checkpoint sync, while witnessed history up to size 7 remains cryptographically pinned.

---

### Offline Verification & Privacy

**Q13. How does offline verification establish trust if the government server is down?**  
The citizen exports a `.btl-proof.json` bundle containing the canonical payload, SHA-256 hash, Ed25519 signature, Merkle inclusion proof, signed checkpoint, and Witness receipt. In `/verify` ("Verify Offline"), the browser's **WebCrypto API** verifies every signature and hash locally—even after stopping the backend.

**Q14. Why shouldn't an offline verifier trust a public key embedded inside an untrusted JSON file?**  
It shouldn't! An attacker could sign fake data with their own key and embed that public key in the JSON. That's why our WebCrypto verifier uses **pinned trust anchors** and enforces a three-state result: `VALID`, `INVALID`, and `INCOMPLETE / UNTRUSTED` whenever trusted Authority/Witness keys are missing.

**Q15. How do you protect citizen personal data (PII) in a public transparency log?**  
Public `/api/v1/records*` responses and `.btl-proof.json` exports redact/mask `recipient_name` (and avoid unnecessary PII in public payloads). Only authenticated department officers with valid RBAC permissions can access unredacted department views, enforced on the backend.

**Q16. Wait—if you redact `recipient_name`, doesn't that break the SHA-256 hash of the canonical payload?**  
The canonical payload used for public verification and proof bundles is designed around non-sensitive structural verification fields (record number, department, document type, metadata hash/summary), while sensitive officer-only fields are separated/redacted so public cryptographic verification still succeeds cleanly.

---

### Keys, Security & Failure Modes

**Q17. What happens if the Authority's Ed25519 signing key is compromised?**  
Our `KeyProvider` abstraction supports key IDs (`signing_key_id`) and key rotation: a retired key is blocked from signing new records while its public key remains retained so historical signatures stay verifiable. In production, private keys must live in an external **KMS/HSM**, and key compromise requires an explicit revocation/rotation ceremony.

**Q18. Does a `VALID` verification prove the land record or certificate is factually true?**  
No! We explicitly distinguish **cryptographic integrity** from **factual truth**. A valid proof proves the record has not been altered since the Authority signed it and was anchored in the log; factual accuracy still depends on the issuing department's verification process.

**Q19. How are amendments and revocations handled without breaking immutability?**  
Records are never overwritten or deleted. An amendment or revocation is appended as a **new linked record** referencing the original `record_number`. Verifying the old record still passes cryptographically, while clearly displaying a **Superseded / Amended** warning pointing to the latest version.

**Q20. How is officer access controlled? Could anyone issue a fake certificate?**  
Privileged endpoints require authenticated sessions with **scrypt-hashed** passwords and role-based access control (`ISSUING_OFFICER`, `DEPARTMENT_ADMIN`, `AUDITOR`), plus tenant department isolation. Public verifiers cannot issue, amend, or reset records.

**Q21. What prevents someone from calling `demo/reset` in production?**  
`POST /api/v1/demo/reset` fails closed in production mode (`APP_ENV=production`) and when a remote Witness is configured. Even locally, it requires coordinated epoch rotation and creates backups rather than silently erasing Witness history.

---

### Performance, Scale & Deployment

**Q22. How fast is verification? Can it handle citizen traffic?**  
In our Sprint 5 benchmarks (`backend/tests/benchmark_sprint5.py`), pure 64-leaf Merkle inclusion verification takes **0.020 ms** median, dual Ed25519 checkpoint + Witness receipt verification takes **0.695 ms** median, and in-process record verification takes **6.911 ms** median (`19.911 ms` over live local HTTP).

**Q23. What is your biggest performance bottleneck right now?**  
Proof-bundle export (`64.687 ms` in-process / `76.140 ms` live HTTP median) recomputes Merkle proof structures on demand. Caching immutable checkpoint tree layers in PostgreSQL/Redis would drop that dramatically at scale.

**Q24. How would this scale nationally across all Indian states and departments?**  
Through **department/state-isolated tenant logs** (each department maintains its own Authority identity, signing key, and schema—never one giant shared PII database) federated under a common verification interface and independent Witness trust domains (as documented in `MULTI_DEPARTMENT_VISION.md`).

**Q25. Have you tested this on PostgreSQL 16?**  
We have written and structurally tested Alembic migrations and PostgreSQL connection pooling in isolated tests, but `test_postgresql_live_migration_and_write` skips on this workstation because PostgreSQL 16 / Docker is not installed locally. We do not claim live PostgreSQL validation without running against an actual PostgreSQL instance.

**Q26. Have you tested mutual TLS (mTLS) between Authority and Witness?**  
Yes in automated integration tests (`tests/test_mtls.py` with disposable test CAs, expired cert rejection, and proxy identity validation), though not yet across two physically separate cloud hosts.

**Q27. What remains before a real government pilot (e.g., Maharashtra Revenue & Land Records)?**  
Five concrete items: (1) Live PostgreSQL 16 cluster validation, (2) Two-host HTTPS/mTLS deployment with independent Witness governance, (3) External KMS/HSM key custody, (4) Departmental SSO/OIDC (e.g., e-Pramaan) integration, and (5) Independent third-party security audit.

**Q28. Why Hindi + English bilingual support?**  
Citizen-facing transparency fails if verification tools only work in English. Our `/verify` and dashboard flows use full Unicode Hindi (`हिंदी`) translations with persisted language preference so citizens can understand cryptographic status and disclaimers in their preferred language.
