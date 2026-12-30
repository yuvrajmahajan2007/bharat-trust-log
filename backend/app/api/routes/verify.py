import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.api.routes.audit import _fetch_witness_status
from app.api.routes.records import GENESIS_PREVIOUS_HASH, _to_public_response
from app.core.config import get_settings
from app.core.database import get_db
from app.models.checkpoint import SignedCheckpoint
from app.models.record import AuditEvent, GovernmentRecord
from app.schemas.record import (
    MerkleProofStep,
    VerifyRequest,
    VerifyResponse,
    WitnessCheckpointResponse,
)
from app.services.checkpoint import get_active_log_id
from app.services.crypto import (
    canonical_record_payload,
    get_public_key_hex,
    sha256_hex,
    verify_digest_signature,
)
from app.services.integrity import evaluate_backdating_discrepancy
from app.services.merkle import (
    compute_merkle_root,
    get_inclusion_proof,
    verify_inclusion_proof,
)
from app.services.retry_queue import get_configured_witness_public_key
from witness.crypto import verify_witness_receipt

router = APIRouter(prefix="/verify", tags=["Verification"])

INTEGRITY_DISCLAIMER = (
    "Cryptographic verification proves this record was signed by the issuing authority key "
    "and has not been altered since anchoring. It does NOT independently verify the factual "
    "truth of the underlying document claims."
)


@router.post("", response_model=VerifyResponse)
def verify_record(payload: VerifyRequest, db: Session = Depends(get_db)) -> VerifyResponse:
    """Verify a government record's hash, Ed25519 signature, chain link, Merkle inclusion, and Witness checkpoint."""
    if not payload.record_number and not payload.document_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either record_number or document_hash",
        )

    query = db.query(GovernmentRecord)
    if payload.record_number and payload.document_hash:
        record = query.filter(
            (GovernmentRecord.record_number == payload.record_number)
            & (GovernmentRecord.document_hash == payload.document_hash)
        ).first()
    elif payload.record_number:
        record = query.filter(GovernmentRecord.record_number == payload.record_number).first()
    else:
        record = query.filter(GovernmentRecord.document_hash == payload.document_hash).first()

    all_records = db.query(GovernmentRecord).order_by(asc(GovernmentRecord.log_index)).all()
    all_hashes = [r.document_hash for r in all_records]
    current_root = compute_merkle_root(all_hashes)

    if not record:
        return VerifyResponse(
            verified=False,
            verification_status="INVALID",
            is_revoked=False,
            witness_verified=False,
            reason="No matching record found in the Bharat Trust Log (or record number and hash do not match).",
            integrity_disclaimer=INTEGRITY_DISCLAIMER,
            record=None,
            current_merkle_root=current_root,
            signature_valid=False,
            merkle_inclusion_valid=False,
            chain_link_valid=False,
            merkle_proof=[],
        )

    try:
        meta = json.loads(record.metadata_json) if record.metadata_json else {}
    except json.JSONDecodeError:
        meta = {}

    recomputed_hash = sha256_hex(
        canonical_record_payload(
            record_number=record.record_number,
            log_index=record.log_index,
            title=record.title,
            department=record.department,
            category=record.category,
            issued_by=record.issued_by,
            recipient_name=record.recipient_name,
            summary=record.summary,
            metadata=meta,
            previous_hash=record.previous_hash,
            record_action=record.record_action,
            version=record.version,
            parent_record_number=record.parent_record_number,
            commitment_salt=record.commitment_salt,
            claimed_issue_date=record.claimed_issue_date,
        )
    )
    hash_intact = recomputed_hash == record.document_hash

    # Verify against the server's trusted public key, NEVER against the key stored in the record alone
    trusted_pub_hex = get_public_key_hex()
    signature_valid = (
        record.public_key_hex == trusted_pub_hex
        and verify_digest_signature(record.document_hash, record.signature_hex, trusted_pub_hex)
    )

    proof_dicts = get_inclusion_proof(all_hashes, record.log_index)
    merkle_inclusion_valid = verify_inclusion_proof(
        record.document_hash,
        proof_dicts,
        current_root,
        index=record.log_index,
        tree_size=len(all_hashes),
    )

    if record.log_index == 0:
        chain_link_valid = record.previous_hash == GENESIS_PREVIOUS_HASH
    else:
        prev_record = next((r for r in all_records if r.log_index == record.log_index - 1), None)
        chain_link_valid = prev_record is not None and record.previous_hash == prev_record.document_hash

    children = (
        db.query(GovernmentRecord)
        .filter(GovernmentRecord.parent_record_number == record.record_number)
        .order_by(desc(GovernmentRecord.log_index))
        .all()
    )
    latest_child = children[0] if children else None
    revocation_child = next(
        (c for c in children if c.record_action == "REVOKED" or c.status == "REVOKED"),
        None,
    )
    is_revoked = (
        record.record_action == "REVOKED"
        or record.status == "REVOKED"
        or revocation_child is not None
    )

    # Cross-check against the latest checkpoint accepted by the Independent Witness
    settings = get_settings()
    active_log_id = get_active_log_id(db)
    witness_compromised = False
    witness_verified = False
    witness_checkpoint_seq = None
    witness_tree_size = None
    witness_accepted_at = None
    witness_detail = ""
    try:
        target_witness_url = settings.get_witness_base_url()
    except ValueError as exc:
        target_witness_url = ""
        witness_compromised = True
        witness_detail = str(exc)

    witness_data = (
        _fetch_witness_status(target_witness_url, active_log_id)
        if target_witness_url
        else None
    )
    if witness_data and witness_data.get("latest_checkpoint"):
        wit_cp = WitnessCheckpointResponse(**witness_data["latest_checkpoint"])
        configured_wit_pub = get_configured_witness_public_key()
        key_matches = (
            not configured_wit_pub
            or wit_cp.witness_public_key_hex == configured_wit_pub
        )
        receipt_sig_ok = bool(
            wit_cp.receipt_hash
            and wit_cp.witness_signature_hex
            and wit_cp.witness_public_key_hex
            and verify_witness_receipt(
                log_id=wit_cp.log_id,
                checkpoint_seq=wit_cp.checkpoint_seq,
                tree_size=wit_cp.tree_size,
                merkle_root=wit_cp.merkle_root,
                checkpoint_hash=wit_cp.checkpoint_hash,
                accepted_at=wit_cp.accepted_at,
                receipt_hash=wit_cp.receipt_hash,
                witness_signature_hex=wit_cp.witness_signature_hex,
                witness_public_key_hex=wit_cp.witness_public_key_hex,
            )
        )
        if not (key_matches and receipt_sig_ok):
            witness_compromised = True
            witness_detail = "Independent witness receipt signature or public key check failed."
        elif len(all_hashes) < wit_cp.tree_size:
            witness_compromised = True
            witness_detail = (
                f"Log rollback detected: authority has {len(all_hashes)} records, "
                f"fewer than witnessed tree_size {wit_cp.tree_size}."
            )
        else:
            recomputed_wit_root = compute_merkle_root(all_hashes[: wit_cp.tree_size])
            if recomputed_wit_root != wit_cp.merkle_root:
                witness_compromised = True
                witness_detail = (
                    f"Split-view/tampering detected: authority Merkle root for first {wit_cp.tree_size} "
                    "records does not match witnessed checkpoint root."
                )
            elif record.log_index >= wit_cp.tree_size:
                witness_detail = (
                    f"Record at log_index={record.log_index} is not yet covered by witnessed "
                    f"checkpoint (tree_size={wit_cp.tree_size})."
                )
            else:
                witness_verified = True
                witness_checkpoint_seq = wit_cp.checkpoint_seq
                witness_tree_size = wit_cp.tree_size
                witness_accepted_at = wit_cp.accepted_at
    elif not witness_compromised:
        witness_detail = (
            "Independent witness is unreachable or has not yet witnessed a checkpoint."
        )

    local_crypto_ok = hash_intact and signature_valid and merkle_inclusion_valid and chain_link_valid
    if not local_crypto_ok or witness_compromised:
        verification_status = "INVALID"
        verified = False
    elif not witness_verified:
        verification_status = "UNABLE_TO_VERIFY"
        verified = False
    else:
        verification_status = "VALID"
        verified = True

    if verification_status == "VALID" and is_revoked:
        rev_ref = revocation_child.record_number if revocation_child else (latest_child.record_number if latest_child else None)
        reason = (
            "REVOKED: This record has been revoked"
            + (f" ({rev_ref})." if rev_ref else ".")
        )
    elif verification_status == "VALID" and latest_child:
        reason = (
            f"Cryptographically valid and witnessed, but note: this record has a newer linked version "
            f"({latest_child.record_number} — {latest_child.record_action})."
        )
    elif verification_status == "VALID":
        reason = (
            "Cryptographically verified: SHA-256 digest, trusted Ed25519 signature, chain link, "
            "Merkle inclusion proof, and independent witness checkpoint are valid."
        )
    elif verification_status == "UNABLE_TO_VERIFY":
        reason = f"Unable to complete independent verification: {witness_detail}"
    else:
        reason = (
            f"Verification failed: {witness_detail}"
            if witness_compromised
            else "Verification failed: cryptographic integrity check did not pass."
        )

    db.add(
        AuditEvent(
            event_type="RECORD_VERIFIED" if verified else "VERIFICATION_FAILED",
            record_id=record.id,
            record_number=record.record_number,
            actor="Public Verification Portal",
            details=reason,
            merkle_root=current_root,
        )
    )
    db.commit()

    checkpoints_asc = db.query(SignedCheckpoint).order_by(asc(SignedCheckpoint.checkpoint_seq)).all()
    _, date_status, discrepancy_days, ts_source = evaluate_backdating_discrepancy(
        rec=record,
        checkpoints_asc=checkpoints_asc,
        tz_name=settings.BACKDATING_TIMEZONE,
        tolerance_days=settings.BACKDATING_TOLERANCE_DAYS,
    )

    return VerifyResponse(
        verified=verified,
        verification_status=verification_status,
        is_revoked=is_revoked,
        witness_verified=witness_verified,
        witness_checkpoint_seq=witness_checkpoint_seq,
        witness_tree_size=witness_tree_size,
        witness_accepted_at=witness_accepted_at,
        reason=reason,
        integrity_disclaimer=INTEGRITY_DISCLAIMER,
        record=_to_public_response(record),
        superseded_by=latest_child.record_number if latest_child else None,
        latest_version_action=latest_child.record_action if latest_child else None,
        current_merkle_root=current_root,
        signature_valid=signature_valid and hash_intact,
        merkle_inclusion_valid=merkle_inclusion_valid,
        chain_link_valid=chain_link_valid,
        date_verification_status=date_status,
        date_discrepancy_days=discrepancy_days,
        date_timestamp_source=ts_source,
        merkle_proof=[MerkleProofStep(**step) for step in proof_dicts],
    )
