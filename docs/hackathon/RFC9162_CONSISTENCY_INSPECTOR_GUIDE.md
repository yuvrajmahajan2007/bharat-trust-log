# RFC 9162 Consistency Inspector Guide (`/auditor`)

1. **Select Tree Sizes or Checkpoints:** Choose `first_size (M)` and `second_size (N)` (`M <= N`) or click a signed checkpoint chip (`CP#seq`).
2. **Inspect Real `SUBPROOF` Nodes:** The inspector calls `GET /api/v1/audit/consistency` to display `first_root`, `second_root`, `log_id`, checkpoint Ed25519 signature validity, Witness acceptance status, and each `SUBPROOF` node hash.
3. **Adversarial Verification (`Test Tampered Proof`):** Flips 1 hex character in-memory and calls `POST /api/v1/audit/consistency/verify` (without modifying the database) to demonstrate `INVALID` rejection.
