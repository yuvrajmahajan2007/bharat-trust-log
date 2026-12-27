# Government Demonstration Master Guide — Bharat Trust Log

**Date:** 2026-12-18  
**Proposed Use Case:** Maharashtra Revenue & Land Records — *Land Record Extract Verification & Amendment History* (Synthetic Data Only)  
**Cross-References:** `docs/GOVERNMENT_CONCEPT_NOTE.md`, `docs/phase-24/DEPARTMENT_PILOT_BLUEPRINT.md`, `docs/phase-25/DEPARTMENT_DEMO_RUNBOOK.md`

## 1. What Bharat Trust Log Does
Bharat Trust Log is an independently developed prototype transparency log that anchors canonical SHA-256 commitments and Ed25519 digital signatures of issued government records into a hash-chained, append-only Merkle log, cross-checked by an independent Witness service.

## 2. Cryptographic & Witness Concepts (Plain Language)
- **SHA-256 Fingerprint:** Produces a unique digital fingerprint of a record's canonical fields; any single-character edit changes the hash (`HASH_TAMPERING_DETECTED`).
- **Ed25519 Signature:** Proves the commitment was signed by the department's Authority keypair.
- **Merkle Tree & RFC 9162 Consistency:** Binds all records into an append-only tree root; RFC 9162 `SUBPROOF` lets auditors verify the log grew without rewriting prior history.
- **Independent Witness:** A separate service with its own database and Ed25519 key that rejects rollback (`tree_size` regression), history forks, and issues signed acceptance receipts.

## 3. What the System Does NOT Prove
- **Factual Truth & Legal Ownership:** Cryptographic verification proves *integrity and version history since anchoring*—it does **not** prove that the underlying facts or legal land ownership are valid, nor does it replace official departmental systems.
- **No Official Approval:** This prototype has no government endorsement, certification, or live integration.
