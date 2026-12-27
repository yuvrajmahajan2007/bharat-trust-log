# Phased Pilot Proposal (Concept Note)

> **Prototype Notice:** This is a conceptual pilot outline for discussion with technical teams. It is not a binding government tender or approved deployment plan.

## Objective

Evaluate Bharat Trust Log in a controlled, non-production sandbox alongside an existing departmental workflow using non-sensitive or synthetic public-order metadata.

## Suggested Phased Approach

- **Phase A — Sandbox Evaluation (4 Weeks):**
  - Deploy Authority and Witness services on two separate isolated cloud VMs with PostgreSQL and HTTPS.
  - Anchor synthetic or already-public gazette/tender metadata to measure throughput, verification latency, and witness sync reliability.
- **Phase B — External Witness & Key Hardening (4 Weeks):**
  - Host the Witness node under an independent administrative domain (e.g., an academic or audit partner).
  - Migrate Ed25519 keys from environment variables to HSM/KMS-backed signing.
- **Phase C — Integration Assessment:**
  - Evaluate officer authentication (SSO / mTLS), role-based access control, and archival retention policies before any production consideration.
