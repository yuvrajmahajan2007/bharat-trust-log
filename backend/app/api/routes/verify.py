import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.api.routes.records import GENESIS_PREVIOUS_HASH, _to_public_response
from app.core.config import get_settings
from app.core.database import get_db
from app.models.checkpoint import SignedCheckpoint
from app.models.record import AuditEvent, GovernmentRecord
from app.schemas.record import MerkleProofStep, VerifyRequest, VerifyResponse
from app.services.crypto import (
    canonical_record_payload,
    sha256_hex,
    verify_digest_signature,
)
from app.services.integrity import evaluate_backdating_discrepancy
from app.services.merkle import (
    compute_merkle_root,
    get_inclusion_proof,
    verify_inclusion_proof,
)

router = APIRouter(prefix="/verify", tags=["Verification"])

INTEGRITY_DISCLAIMER = (
    "Cryptographic verification proves this record was signed by the issuing authority key "
    "and has not been altered since anchoring. It does NOT independently verify the factual "
    "truth of the underlying document claims."
)


@router.post("", response_model=VerifyResponse)
def verify_record(payload: VerifyRequest, db: Session = Depends(get_db)) -> VerifyResponse:
    """Verify a government record's hash, Ed25519 signature, chain link, and Merkle inclusion."""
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

    signature_valid = verify_digest_signature(
        record.document_hash, record.signature_hex, record.public_key_hex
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

    latest_child = (
        db.query(GovernmentRecord)
        .filter(GovernmentRecord.parent_record_number == record.record_number)
        .order_by(desc(GovernmentRecord.log_index))
        .first()
    )

    verified = hash_intact and signature_valid and merkle_inclusion_valid and chain_link_valid
    if verified and latest_child:
        reason = (
            f"Cryptographically valid, but note: this record has a newer linked version "
            f"({latest_child.record_number} — {latest_child.record_action})."
        )
    elif verified:
        reason = (
            "Cryptographically verified: SHA-256 digest, Ed25519 signature, chain link, "
            "and Merkle inclusion proof are valid."
        )
    else:
        reason = "Verification failed: cryptographic integrity check did not pass."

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

    settings = get_settings()
    checkpoints_asc = db.query(SignedCheckpoint).order_by(asc(SignedCheckpoint.checkpoint_seq)).all()
    _, date_status, discrepancy_days, ts_source = evaluate_backdating_discrepancy(
        rec=record,
        checkpoints_asc=checkpoints_asc,
        tz_name=settings.BACKDATING_TIMEZONE,
        tolerance_days=settings.BACKDATING_TOLERANCE_DAYS,
    )

    return VerifyResponse(
        verified=verified,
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
