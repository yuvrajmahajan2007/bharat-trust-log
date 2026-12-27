# Limitations and Future Scope

> **Prototype Notice:** This document transparently lists the known limitations of the current prototype.

## Current Prototype Limitations

1. **Not RFC 9162 Compact Consistency Proofs:** Because the Merkle Tree uses odd-node duplication, the witness verifies prefix-root continuity using `leaf_hashes` (`PREFIX_ROOT_VERIFIED`) rather than compact `O(log N)` RFC 9162 `SUBPROOF` without leaves.
2. **Single-Key Authority Issuance & Unauthenticated Form:** Department issuance (`POST /api/v1/records`) does not yet enforce per-officer authentication (JWT/SSO/mTLS) or department-specific signing keys.
3. **In-Memory Nonce Cache on Witness:** Service authentication nonces are stored in memory; multi-worker witness deployments would require a shared Redis/database nonce store.
4. **Local Demonstration Environment:** When running locally on a single machine, the Witness process is separate at the process/database level but not geographically or administratively independent.
5. **No Official Certification:** This prototype is not certified under any statutory IT Act, CERT-In audit, or government compliance framework.

## Future Scope

- Migrate Merkle Tree construction to RFC 9162 unbalanced trees for compact `SUBPROOF` consistency verification.
- Add HSM/KMS key management and mutual TLS (mTLS) between Authority and Witness.
- Add officer authentication (OAuth2 / OIDC) and per-department Ed25519 sub-keys.
- Support multiple independent witness nodes with quorum-based checkpoint acceptance.
