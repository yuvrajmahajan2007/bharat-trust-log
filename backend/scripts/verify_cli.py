#!/usr/bin/env python3
"""
Standalone offline CLI verifier for Bharat Trust Log (.btl-proof.json) bundles.

Usage:
    python backend/scripts/verify_cli.py path/to/record.btl-proof.json \
        [--authority-pub-key <HEX>] \
        [--witness-pub-key <HEX>]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.checkpoint import verify_checkpoint_signature  # noqa: E402
from app.services.crypto import (  # noqa: E402
    canonical_record_payload,
    sha256_hex,
    verify_digest_signature,
)
from app.services.merkle import verify_inclusion_proof  # noqa: E402
from witness.crypto import verify_witness_receipt  # noqa: E402


def verify_proof_bundle(
    bundle: Dict[str, Any],
    authority_pub_key: Optional[str] = None,
    witness_pub_key: Optional[str] = None,
) -> Tuple[bool, List[Tuple[str, str, str]], List[str]]:
    """
    Independently verify a .btl-proof.json bundle.

    Returns:
        (all_passed, results[(name, status, detail)], warnings)
    """
    results: List[Tuple[str, str, str]] = []
    warnings: List[str] = []

    # Resolve Authority public key
    embedded_auth_key = str(bundle.get("public_key_hex") or "").strip()
    if authority_pub_key:
        auth_key = authority_pub_key.strip()
    else:
        auth_key = embedded_auth_key
        warnings.append(
            "Authority public key not pinned via --authority-pub-key; "
            "falling back to public_key_hex embedded in bundle."
        )

    # 1. SHA-256 salted canonical commitment hash
    cpayload = bundle.get("canonical_payload")
    expected_doc_hash = str(bundle.get("document_hash") or "").strip()
    if isinstance(cpayload, dict) and expected_doc_hash:
        canonical_str = canonical_record_payload(
            record_number=str(cpayload.get("record_number", "")),
            log_index=int(cpayload.get("log_index", -1)),
            title=str(cpayload.get("title", "")),
            department=str(cpayload.get("department", "")),
            category=str(cpayload.get("category", "")),
            issued_by=str(cpayload.get("issued_by", "")),
            recipient_name=cpayload.get("recipient_name") or "",
            summary=str(cpayload.get("summary", "")),
            metadata=cpayload.get("metadata") or {},
            previous_hash=str(cpayload.get("previous_hash", "")),
            record_action=str(cpayload.get("record_action", "ISSUED")),
            version=int(cpayload.get("version", 1)),
            parent_record_number=cpayload.get("parent_record_number") or "",
            commitment_salt=str(cpayload.get("commitment_salt", "")),
            claimed_issue_date=cpayload.get("claimed_issue_date"),
        )
        computed_hash = sha256_hex(canonical_str)
        hash_ok = computed_hash == expected_doc_hash
        results.append((
            "1. SHA-256 Salted Canonical Commitment",
            "PASS" if hash_ok else "FAIL",
            f"computed={computed_hash[:16]}... expected={expected_doc_hash[:16]}...",
        ))
    else:
        results.append((
            "1. SHA-256 Salted Canonical Commitment",
            "FAIL",
            "Missing canonical_payload or document_hash in bundle.",
        ))

    # 2. Ed25519 Authority signature (record + checkpoint if present)
    sig_hex = str(bundle.get("signature_hex") or "").strip()
    rec_sig_ok = bool(
        auth_key and expected_doc_hash and sig_hex and verify_digest_signature(expected_doc_hash, sig_hex, auth_key)
    )
    checkpoint = bundle.get("checkpoint")
    cp_sig_ok = True
    if isinstance(checkpoint, dict):
        cp_sig_ok = verify_checkpoint_signature(
            log_id=str(checkpoint.get("log_id", "")),
            checkpoint_seq=int(checkpoint.get("checkpoint_seq", 0)),
            tree_size=int(checkpoint.get("tree_size", 0)),
            merkle_root=str(checkpoint.get("merkle_root", "")),
            timestamp=str(checkpoint.get("timestamp", "")),
            checkpoint_hash=str(checkpoint.get("checkpoint_hash", "")),
            signature_hex=str(checkpoint.get("signature_hex", "")),
            public_key_hex=auth_key,
        )
    auth_ok = rec_sig_ok and cp_sig_ok
    results.append((
        "2. Ed25519 Authority Signature",
        "PASS" if auth_ok else "FAIL",
        f"record_sig={'OK' if rec_sig_ok else 'INVALID'}, checkpoint_sig={'OK' if cp_sig_ok else 'INVALID'}",
    ))

    # 3. Unified RFC 9162 Merkle inclusion proof
    if isinstance(checkpoint, dict) and checkpoint.get("merkle_root"):
        expected_root = str(checkpoint["merkle_root"])
        merkle_ok = verify_inclusion_proof(
            leaf_hex=expected_doc_hash,
            proof=bundle.get("merkle_proof") or [],
            expected_root=expected_root,
            index=int(bundle.get("log_index", -1)),
            tree_size=int(bundle.get("tree_size", 0)),
        )
        results.append((
            "3. RFC 9162 Merkle Inclusion Proof",
            "PASS" if merkle_ok else "FAIL",
            f"leaf_index={bundle.get('log_index')} tree_size={bundle.get('tree_size')} root={expected_root[:16]}...",
        ))
    else:
        results.append((
            "3. RFC 9162 Merkle Inclusion Proof",
            "FAIL",
            "Missing signed checkpoint merkle_root to verify inclusion against.",
        ))

    # 4. Independent Witness receipt Ed25519 signature (if present)
    witness_receipt = bundle.get("witness_receipt")
    if isinstance(witness_receipt, dict):
        embedded_wit_key = str(witness_receipt.get("witness_public_key_hex") or "").strip()
        if witness_pub_key:
            wit_key = witness_pub_key.strip()
        else:
            wit_key = embedded_wit_key
            warnings.append(
                "Witness public key not pinned via --witness-pub-key; "
                "falling back to witness_public_key_hex embedded in bundle."
            )

        receipt_sig_ok = bool(
            wit_key
            and verify_witness_receipt(
                log_id=str(witness_receipt.get("log_id", "")),
                checkpoint_seq=int(witness_receipt.get("checkpoint_seq", 0)),
                tree_size=int(witness_receipt.get("tree_size", 0)),
                merkle_root=str(witness_receipt.get("merkle_root", "")),
                checkpoint_hash=str(witness_receipt.get("checkpoint_hash", "")),
                accepted_at=str(witness_receipt.get("accepted_at", "")),
                receipt_hash=str(witness_receipt.get("receipt_hash", "")),
                witness_signature_hex=str(witness_receipt.get("witness_signature_hex", "")),
                witness_public_key_hex=wit_key,
            )
        )
        binding_ok = isinstance(checkpoint, dict) and (
            witness_receipt.get("checkpoint_hash") == checkpoint.get("checkpoint_hash")
            and witness_receipt.get("merkle_root") == checkpoint.get("merkle_root")
        )
        wit_ok = receipt_sig_ok and binding_ok
        results.append((
            "4. Independent Witness Receipt Signature",
            "PASS" if wit_ok else "FAIL",
            f"receipt_sig={'OK' if receipt_sig_ok else 'INVALID'}, checkpoint_binding={'OK' if binding_ok else 'MISMATCH'}",
        ))
    else:
        results.append((
            "4. Independent Witness Receipt Signature",
            "SKIP",
            "No witness_receipt present in bundle.",
        ))

    # 5. Bundle Metadata Consistency (cross-validate duplicated identity & tree fields)
    consistency_errors: List[str] = []
    if isinstance(cpayload, dict):
        if (
            not isinstance(bundle.get("record_number"), str)
            or not isinstance(cpayload.get("record_number"), str)
            or bundle.get("record_number") != cpayload.get("record_number")
        ):
            consistency_errors.append(
                f"record_number mismatch (bundle={bundle.get('record_number')!r}, canonical_payload={cpayload.get('record_number')!r})"
            )
        if (
            isinstance(bundle.get("log_index"), bool)
            or not isinstance(bundle.get("log_index"), int)
            or isinstance(cpayload.get("log_index"), bool)
            or not isinstance(cpayload.get("log_index"), int)
            or bundle.get("log_index") != cpayload.get("log_index")
        ):
            consistency_errors.append(
                f"log_index mismatch (bundle={bundle.get('log_index')!r}, canonical_payload={cpayload.get('log_index')!r})"
            )
        if (
            isinstance(bundle.get("version"), bool)
            or not isinstance(bundle.get("version"), int)
            or isinstance(cpayload.get("version"), bool)
            or not isinstance(cpayload.get("version"), int)
            or bundle.get("version") != cpayload.get("version")
        ):
            consistency_errors.append(
                f"version mismatch (bundle={bundle.get('version')!r}, canonical_payload={cpayload.get('version')!r})"
            )
    else:
        consistency_errors.append("missing canonical_payload dict for metadata cross-validation")

    if isinstance(checkpoint, dict):
        if (
            isinstance(bundle.get("tree_size"), bool)
            or not isinstance(bundle.get("tree_size"), int)
            or isinstance(checkpoint.get("tree_size"), bool)
            or not isinstance(checkpoint.get("tree_size"), int)
            or bundle.get("tree_size") != checkpoint.get("tree_size")
        ):
            consistency_errors.append(
                f"tree_size mismatch (bundle={bundle.get('tree_size')!r}, checkpoint={checkpoint.get('tree_size')!r})"
            )
        if (
            not isinstance(bundle.get("log_id"), str)
            or not isinstance(checkpoint.get("log_id"), str)
            or bundle.get("log_id") != checkpoint.get("log_id")
        ):
            consistency_errors.append(
                f"log_id mismatch (bundle={bundle.get('log_id')!r}, checkpoint={checkpoint.get('log_id')!r})"
            )

    if isinstance(witness_receipt, dict) and isinstance(checkpoint, dict):
        if (
            isinstance(witness_receipt.get("tree_size"), bool)
            or not isinstance(witness_receipt.get("tree_size"), int)
            or witness_receipt.get("tree_size") != checkpoint.get("tree_size")
        ):
            consistency_errors.append(
                f"tree_size mismatch (witness_receipt={witness_receipt.get('tree_size')!r}, checkpoint={checkpoint.get('tree_size')!r})"
            )
        if (
            not isinstance(witness_receipt.get("log_id"), str)
            or not isinstance(checkpoint.get("log_id"), str)
            or witness_receipt.get("log_id") != checkpoint.get("log_id")
        ):
            consistency_errors.append(
                f"log_id mismatch (witness_receipt={witness_receipt.get('log_id')!r}, checkpoint={checkpoint.get('log_id')!r})"
            )
        if (
            isinstance(witness_receipt.get("checkpoint_seq"), bool)
            or not isinstance(witness_receipt.get("checkpoint_seq"), int)
            or isinstance(checkpoint.get("checkpoint_seq"), bool)
            or not isinstance(checkpoint.get("checkpoint_seq"), int)
            or witness_receipt.get("checkpoint_seq") != checkpoint.get("checkpoint_seq")
        ):
            consistency_errors.append(
                f"checkpoint_seq mismatch (witness_receipt={witness_receipt.get('checkpoint_seq')!r}, checkpoint={checkpoint.get('checkpoint_seq')!r})"
            )

    results.append((
        "5. Bundle Metadata Consistency",
        "PASS" if not consistency_errors else "FAIL",
        (
            "Top-level bundle metadata matches canonical_payload, checkpoint, and witness_receipt."
            if not consistency_errors
            else "Inconsistent bundle metadata: " + "; ".join(consistency_errors)
        ),
    ))

    all_passed = all(status in {"PASS", "SKIP"} for _, status, _ in results)
    return all_passed, results, warnings


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Standalone offline verifier for Bharat Trust Log (.btl-proof.json) bundles."
    )
    parser.add_argument("bundle_path", help="Path to the .btl-proof.json file")
    parser.add_argument(
        "--authority-pub-key",
        default=None,
        help="Pinned Authority Ed25519 public key (hex). Falls back to bundle key with a warning if omitted.",
    )
    parser.add_argument(
        "--witness-pub-key",
        default=None,
        help="Pinned Witness Ed25519 public key (hex). Falls back to bundle key with a warning if omitted.",
    )
    args = parser.parse_args(argv)

    bundle_file = Path(args.bundle_path)
    if not bundle_file.is_file():
        print(f"[ERROR] Proof bundle file not found: {bundle_file}", file=sys.stderr)
        return 1

    try:
        bundle = json.loads(bundle_file.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[ERROR] Failed to parse JSON from {bundle_file}: {exc}", file=sys.stderr)
        return 1

    print("=" * 72)
    print("Bharat Trust Log — Standalone Offline Proof Bundle Verifier")
    print(f"Bundle : {bundle_file}")
    print(f"Record : {bundle.get('record_number', 'UNKNOWN')} (log_index={bundle.get('log_index')}, tree_size={bundle.get('tree_size')})")
    print("=" * 72)

    all_passed, results, warnings = verify_proof_bundle(
        bundle,
        authority_pub_key=args.authority_pub_key,
        witness_pub_key=args.witness_pub_key,
    )

    for warn in warnings:
        print(f"[WARN] {warn}")
    if warnings:
        print("-" * 72)

    for name, check_status, detail in results:
        print(f"[{check_status}] {name}")
        print(f"       {detail}")

    print("=" * 72)
    print(f"OVERALL VERDICT: {'VALID (ALL CHECKS PASSED)' if all_passed else 'INVALID (VERIFICATION FAILED)'}")
    print("=" * 72)
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
