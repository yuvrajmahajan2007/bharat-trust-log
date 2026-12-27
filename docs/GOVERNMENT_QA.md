# Government Q&A (Factual Reference)

> **Prototype Notice:** Answers below reflect the exact verified implementation of the Bharat Trust Log prototype.

1. **Is this an official government system?**  
   No. Bharat Trust Log is an independently developed technical prototype and proof-of-concept. It has no official government approval, endorsement, or integration.

2. **Does it prove a certificate is factually genuine?**  
   No. Cryptographic verification proves **data integrity and origin** (that the record was signed by the Authority key and has not been altered since anchoring). It does **not** verify the factual truth of the underlying claims.

3. **Can an issued record be silently edited?**  
   Any direct modification to stored record fields (`title`, `summary`, `department`, `previous_hash`, etc.) breaks the canonical SHA-256 hash and triggers `HASH_TAMPERING_DETECTED` (`COMPROMISED`) in the Auditor integrity scanner and fails citizen verification.

4. **What happens when a certificate is amended?**  
   The original record remains untouched. A new linked record is appended with `record_action="AMENDED"`, `parent_record_number`, and incremented `version`. Verifying the original record shows an amber **Version Notice** linking to the newer entry.

5. **What happens if a record is revoked?**  
   A new linked record is appended with `record_action="REVOKED"` and `parent_record_number`. The original record remains in history for auditability, while verification alerts the verifier to the newer revocation entry.

6. **Can citizens verify records independently?**  
   Citizens can verify any record via `/verify` using its Record Number, SHA-256 hash, or QR code URL, inspecting the Ed25519 signature, hash-chain link, and Merkle inclusion proof.

7. **What does the Witness do?**  
   The Witness is a separate service with its own database and Ed25519 keypair. It verifies Authority checkpoints, rejects lower `tree_size` or conflicting Merkle roots, and signs an acceptance receipt.

8. **Is the Witness geographically independent today?**  
   No. In the current local demonstration, both Authority (`127.0.0.1:8000`) and Witness (`127.0.0.1:8001`) run on the same machine. Remote two-host HTTPS deployment is supported in configuration (`WITNESS_BASE_URL`) but not yet deployed on cloud infrastructure.

9. **What happens if the Witness is offline?**  
   The Authority reports `witness_health: UNREACHABLE`, queues checkpoints in `witness_delivery_queue` (`RETRYING`) with exponential backoff, and delivers them in strict `checkpoint_seq` order when the Witness recovers. It never falsely marks an undelivered checkpoint as `WITNESSED`.

10. **Is officer authentication implemented?**  
    No (`SEC-01`). The prototype's `/department` issuance endpoint does not yet enforce officer login or RBAC. Officer authentication (OAuth2/OIDC or mTLS) is required before any pilot with real users.

11. **Where is data stored?**  
    In the local prototype, Authority data is stored in `backend/bharat_trust_log.db` (SQLite) and Witness data in `backend/witness/witness.db` (SQLite). `docker-compose.yml` is configured for PostgreSQL 16 for containerized deployment.

12. **Is personal data written to a public blockchain?**  
    No. There is no public blockchain, and the prototype uses strictly synthetic demonstration records with no real citizen PII.

13. **Is this blockchain-based?**  
    No. It is an append-only cryptographic transparency log (similar to Certificate Transparency) using SHA-256, Merkle Trees, Ed25519 signatures, and an independent Witness—without mining, tokens, or consensus overhead.

14. **Does it use RFC 9162 compact proofs?**  
    No (`SEC-03`). Because the Merkle tree uses odd-node duplication, the Witness verifies prefix-root continuity using `leaf_hashes` (`PREFIX_ROOT_VERIFIED`) rather than compact `O(log N)` RFC 9162 `SUBPROOF` without leaves.

15. **Has it been security certified?**  
    No. No formal CERT-In, ISO, or statutory security audit has been performed.

16. **Can it integrate with existing departmental systems?**  
    Technically, any system can call `POST /api/v1/records` over REST/JSON, but no departmental integration has been built or tested in this prototype.

17. **What additional reviews are needed before real-data use?**  
    Officer authentication (`SEC-01`), remote independent Witness hosting (`SEC-02`), KMS/HSM key management (`SEC-05`), Redis nonce store (`SEC-04`), formal security audit, and legal/privacy review.

18. **How would a controlled pilot work?**  
    Start with a two-host synthetic sandbox (`docs/GOVERNMENT_PILOT_PROPOSAL.md`), add officer authentication and KMS keys, and evaluate one non-sensitive document workflow under department supervision.

19. **What are the current technical limitations?**  
    Unauthenticated issuance, same-host local Witness in demo, SQLite in local demo, in-memory Witness nonce cache, and non-RFC-9162 prefix consistency proofs.

20. **What is the proposed next step?**  
    Technical review of the prototype, `ACCEPTANCE_TEST_REPORT.md`, and `SECURITY_GAP_REGISTER.md` to decide whether to proceed to a two-VM synthetic sandbox pilot.
