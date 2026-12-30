import hmac
import json
from datetime import datetime, timezone
import secrets
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import asc, desc, func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.checkpoint import SignedCheckpoint
from app.models.record import AuditEvent, GovernmentRecord
from app.models.user import User
from app.schemas.record import (
    CheckpointResponse,
    MerkleProofStep,
    ProofBundleCanonicalPayload,
    ProofBundleResponse,
    PublicRecordResponse,
    RecordCreate,
    RecordResponse,
    WitnessCheckpointResponse,
)
from app.services.auth import (
    ROLE_DEPARTMENT_ADMIN,
    ROLE_ISSUING_OFFICER,
    extract_token_from_request,
    require_roles,
    resolve_session_user,
)
from app.services.checkpoint import get_active_log_id, issue_signed_checkpoint
from app.services.crypto import (
    canonical_record_payload,
    get_key_fingerprint,
    sha256_hex,
    sign_digest_hex,
)
from app.services.merkle import compute_merkle_root, get_inclusion_proof
from app.services.qr_service import (
    build_verification_url,
    generate_qr_data_uri,
    generate_qr_png_bytes,
)
from app.services.retry_queue import enqueue_checkpoint, process_pending_queue

router = APIRouter(prefix="/records", tags=["Records"])

GENESIS_PREVIOUS_HASH = "0" * 64
SENSITIVE_METADATA_KEYS = {
    "aadhaar",
    "pan",
    "phone",
    "mobile",
    "email",
    "address",
    "dob",
    "date_of_birth",
    "roll_no",
    "bank_account",
    "passport",
}


def _redact_metadata(meta: dict) -> dict:
    redacted: dict = {}
    for k, v in meta.items():
        if str(k).strip().lower() in SENSITIVE_METADATA_KEYS:
            redacted[k] = "[REDACTED]"
        elif isinstance(v, dict):
            redacted[k] = _redact_metadata(v)
        else:
            redacted[k] = v
    return redacted


def _to_public_response(record: GovernmentRecord) -> PublicRecordResponse:
    try:
        meta = json.loads(record.metadata_json) if record.metadata_json else {}
    except json.JSONDecodeError:
        meta = {}
    return PublicRecordResponse(
        id=record.id,
        record_number=record.record_number,
        log_index=record.log_index,
        title=record.title,
        department=record.department,
        category=record.category,
        issued_by=record.issued_by,
        recipient_name=None,
        recipient_redacted=bool(record.recipient_name),
        summary=record.summary,
        metadata=_redact_metadata(meta) if isinstance(meta, dict) else {},
        document_hash=record.document_hash,
        previous_hash=record.previous_hash,
        merkle_root_at_issue=record.merkle_root_at_issue,
        signature_hex=record.signature_hex,
        public_key_hex=record.public_key_hex,
        record_action=record.record_action,
        version=record.version,
        parent_record_number=record.parent_record_number,
        claimed_issue_date=record.claimed_issue_date,
        status=record.status,
        created_at=record.created_at,
    )


def _to_response(
    record: GovernmentRecord,
    holder_token: Optional[str] = None,
    qr_verification_url: Optional[str] = None,
) -> RecordResponse:
    try:
        meta = json.loads(record.metadata_json) if record.metadata_json else {}
    except json.JSONDecodeError:
        meta = {}
    return RecordResponse(
        id=record.id,
        record_number=record.record_number,
        log_index=record.log_index,
        title=record.title,
        department=record.department,
        category=record.category,
        issued_by=record.issued_by,
        recipient_name=record.recipient_name,
        summary=record.summary,
        metadata=meta,
        document_hash=record.document_hash,
        previous_hash=record.previous_hash,
        merkle_root_at_issue=record.merkle_root_at_issue,
        signature_hex=record.signature_hex,
        public_key_hex=record.public_key_hex,
        record_action=record.record_action,
        version=record.version,
        parent_record_number=record.parent_record_number,
        claimed_issue_date=record.claimed_issue_date,
        holder_token=holder_token,
        qr_verification_url=qr_verification_url,
        status=record.status,
        created_at=record.created_at,
    )


def _anchor_record_internal(
    payload: RecordCreate,
    db: Session,
    enforced_department: Optional[str] = None,
) -> RecordResponse:
    """Internal helper to anchor a government record into the transparency log."""
    if enforced_department and payload.department != enforced_department:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant record issuance is forbidden.",
        )

    version = 1
    if payload.record_action in ("AMENDED", "REVOKED"):
        if not payload.parent_record_number:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="parent_record_number is required for AMENDED or REVOKED records.",
            )
        parent = (
            db.query(GovernmentRecord)
            .filter(GovernmentRecord.record_number == payload.parent_record_number)
            .first()
        )
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Parent record {payload.parent_record_number} not found.",
            )
        if enforced_department and parent.department != enforced_department:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant amendment or revocation is forbidden.",
            )
        if parent.record_action == "REVOKED" or parent.status == "REVOKED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Record {payload.parent_record_number} is already revoked and cannot be amended or revoked again.",
            )
        existing_revocation = (
            db.query(GovernmentRecord)
            .filter(
                (GovernmentRecord.parent_record_number == payload.parent_record_number)
                & (
                    (GovernmentRecord.record_action == "REVOKED")
                    | (GovernmentRecord.status == "REVOKED")
                )
            )
            .first()
        )
        if existing_revocation:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Record {payload.parent_record_number} has already been revoked by {existing_revocation.record_number}.",
            )
        latest_child = (
            db.query(GovernmentRecord)
            .filter(GovernmentRecord.parent_record_number == payload.parent_record_number)
            .order_by(desc(GovernmentRecord.version))
            .first()
        )
        version = (latest_child.version + 1) if latest_child else (parent.version + 1)

    latest_record = db.query(GovernmentRecord).order_by(desc(GovernmentRecord.log_index)).first()
    next_index = (latest_record.log_index + 1) if latest_record else 0
    previous_hash = latest_record.document_hash if latest_record else GENESIS_PREVIOUS_HASH

    year = datetime.now(timezone.utc).year
    record_number = f"BTL-{year}-{next_index + 1:06d}"
    commitment_salt = secrets.token_hex(32)
    raw_holder_token = secrets.token_urlsafe(24)
    holder_token_hash = sha256_hex(raw_holder_token)

    canonical = canonical_record_payload(
        record_number=record_number,
        log_index=next_index,
        title=payload.title,
        department=payload.department,
        category=payload.category,
        issued_by=payload.issued_by,
        recipient_name=payload.recipient_name,
        summary=payload.summary,
        metadata=payload.metadata,
        previous_hash=previous_hash,
        record_action=payload.record_action,
        version=version,
        parent_record_number=payload.parent_record_number,
        commitment_salt=commitment_salt,
        claimed_issue_date=payload.claimed_issue_date,
    )
    document_hash = sha256_hex(canonical)
    signature_hex, public_key_hex = sign_digest_hex(document_hash)

    existing_hashes = [
        row[0]
        for row in db.query(GovernmentRecord.document_hash)
        .order_by(asc(GovernmentRecord.log_index))
        .all()
    ]
    existing_hashes.append(document_hash)
    merkle_root = compute_merkle_root(existing_hashes)

    record = GovernmentRecord(
        record_number=record_number,
        log_index=next_index,
        title=payload.title,
        department=payload.department,
        category=payload.category,
        issued_by=payload.issued_by,
        recipient_name=payload.recipient_name,
        summary=payload.summary,
        metadata_json=json.dumps(payload.metadata, ensure_ascii=False),
        document_hash=document_hash,
        commitment_salt=commitment_salt,
        holder_token_hash=holder_token_hash,
        previous_hash=previous_hash,
        merkle_root_at_issue=merkle_root,
        signature_hex=signature_hex,
        public_key_hex=public_key_hex,
        record_action=payload.record_action,
        version=version,
        parent_record_number=payload.parent_record_number,
        claimed_issue_date=payload.claimed_issue_date,
        status="REVOKED" if payload.record_action == "REVOKED" else "VERIFIED",
    )
    db.add(record)
    db.flush()

    event_type = (
        "RECORD_REVOKED"
        if payload.record_action == "REVOKED"
        else "RECORD_AMENDED"
        if payload.record_action == "AMENDED"
        else "RECORD_ISSUED"
    )
    audit_event = AuditEvent(
        event_type=event_type,
        record_id=record.id,
        record_number=record.record_number,
        actor=payload.issued_by,
        details=(
            f"{payload.record_action} {record.title} ({payload.department}) at log index {next_index}"
            + (f" referencing {payload.parent_record_number}" if payload.parent_record_number else "")
        ),
        merkle_root=merkle_root,
    )
    db.add(audit_event)
    db.commit()
    db.refresh(record)

    # Automatically issue a signed checkpoint and queue it for Witness delivery.
    # If Witness is unreachable, issuance still succeeds and delivery remains queued.
    if get_settings().AUTO_CHECKPOINT_ON_RECORD_ISSUE:
        cp = issue_signed_checkpoint(db)
        enqueue_checkpoint(db, cp, existing_hashes)
        try:
            process_pending_queue(db, force_all=False)
        except Exception:
            pass

    holder_qr_url = build_verification_url(
        record.record_number,
        record.document_hash,
        holder_token=raw_holder_token,
    )
    return _to_response(
        record,
        holder_token=raw_holder_token,
        qr_verification_url=holder_qr_url,
    )


@router.post("", response_model=RecordResponse, status_code=status.HTTP_201_CREATED)
def create_record(
    payload: RecordCreate,
    current_user: User = Depends(require_roles(ROLE_ISSUING_OFFICER)),
    db: Session = Depends(get_db),
) -> RecordResponse:
    """Anchor a new government record (Issuing Officer role + department tenant match required)."""
    return _anchor_record_internal(payload, db, enforced_department=current_user.department)


@router.get("/department/protected", response_model=List[RecordResponse])
def list_department_protected_records(
    department: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles(ROLE_ISSUING_OFFICER, ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> List[RecordResponse]:
    """List records strictly scoped to the authenticated officer/admin's own department."""
    if department and department.lower() != current_user.department.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant record access is forbidden.",
        )
    records = (
        db.query(GovernmentRecord)
        .filter(func.lower(GovernmentRecord.department) == current_user.department.lower())
        .order_by(desc(GovernmentRecord.log_index))
        .limit(100)
        .all()
    )
    return [_to_response(r) for r in records]


@router.get("/department/protected/{record_identifier}", response_model=RecordResponse)
def get_department_protected_record(
    record_identifier: str,
    current_user: User = Depends(require_roles(ROLE_ISSUING_OFFICER, ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> RecordResponse:
    """Fetch unredacted record details strictly for an authorized officer/admin of the same department."""
    record = (
        db.query(GovernmentRecord)
        .filter(
            (GovernmentRecord.id == record_identifier)
            | (GovernmentRecord.record_number == record_identifier)
            | (GovernmentRecord.document_hash == record_identifier)
        )
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if record.department.lower() != current_user.department.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant protected record access is forbidden.",
        )
    return _to_response(record)


@router.get("", response_model=List[PublicRecordResponse])
def list_records(
    department: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> List[PublicRecordResponse]:
    """List anchored government records (public view with personal fields redacted)."""
    query = db.query(GovernmentRecord)
    if department:
        query = query.filter(func.lower(GovernmentRecord.department) == department.lower())
    if category:
        query = query.filter(func.lower(GovernmentRecord.category) == category.lower())
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (GovernmentRecord.title.ilike(pattern))
            | (GovernmentRecord.record_number.ilike(pattern))
            | (GovernmentRecord.document_hash.ilike(pattern))
        )

    records = (
        query.order_by(desc(GovernmentRecord.log_index))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_to_public_response(r) for r in records]


@router.get("/{record_identifier}", response_model=PublicRecordResponse)
def get_record(record_identifier: str, db: Session = Depends(get_db)) -> PublicRecordResponse:
    """Fetch a single government record (public view with personal fields redacted)."""
    record = (
        db.query(GovernmentRecord)
        .filter(
            (GovernmentRecord.id == record_identifier)
            | (GovernmentRecord.record_number == record_identifier)
            | (GovernmentRecord.document_hash == record_identifier)
        )
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return _to_public_response(record)


@router.get("/{record_identifier}/qr")
def get_record_qr(
    record_identifier: str,
    format: str = Query(default="png", pattern="^(png|json)$"),
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Generate a verification QR code for a government record."""
    record = (
        db.query(GovernmentRecord)
        .filter(
            (GovernmentRecord.id == record_identifier)
            | (GovernmentRecord.record_number == record_identifier)
            | (GovernmentRecord.document_hash == record_identifier)
        )
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    validated_token: Optional[str] = None
    if token and record.holder_token_hash and hmac.compare_digest(sha256_hex(token.strip()), record.holder_token_hash):
        validated_token = token.strip()

    verify_url = build_verification_url(
        record.record_number,
        record.document_hash,
        holder_token=validated_token,
    )
    if format == "json":
        return {
            "record_number": record.record_number,
            "document_hash": record.document_hash,
            "verification_url": verify_url,
            "qr_data_uri": generate_qr_data_uri(verify_url),
        }

    png_bytes = generate_qr_png_bytes(verify_url)
    return Response(content=png_bytes, media_type="image/png")


@router.get("/{record_identifier}/proof-bundle", response_model=ProofBundleResponse)
def get_record_proof_bundle(
    record_identifier: str,
    request: Request,
    download: bool = Query(default=False),
    token: Optional[str] = Query(default=None),
    holder_token: Optional[str] = Query(default=None),
    x_holder_token: Optional[str] = Header(default=None, alias="X-Holder-Token"),
    db: Session = Depends(get_db),
):
    """
    Export a self-contained offline verification bundle (.btl-proof.json) containing
    canonical payload (with commitment_salt), SHA-256 hash, Ed25519 signature, Merkle
    inclusion proof, signed checkpoint, and latest verifiable Witness receipt.
    Accessible with a valid record holder token OR authenticated ISSUING_OFFICER /
    DEPARTMENT_ADMIN of the same department.
    """
    record = (
        db.query(GovernmentRecord)
        .filter(
            (GovernmentRecord.id == record_identifier)
            | (GovernmentRecord.record_number == record_identifier)
            | (GovernmentRecord.document_hash == record_identifier)
        )
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    provided_token = (token or holder_token or x_holder_token or "").strip()
    if provided_token:
        if not record.holder_token_hash or not hmac.compare_digest(
            sha256_hex(provided_token), record.holder_token_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid holder token for proof bundle export.",
            )
    else:
        raw_session = extract_token_from_request(request)
        if not raw_session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or valid holder token required.",
            )
        current_user = resolve_session_user(db, raw_session)
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid, expired, or revoked session.",
            )
        if current_user.role not in (ROLE_ISSUING_OFFICER, ROLE_DEPARTMENT_ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: role '{current_user.role}' is not permitted for this operation.",
            )
        if record.department.lower() != current_user.department.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant proof bundle export is forbidden.",
            )

    try:
        meta = json.loads(record.metadata_json) if record.metadata_json else {}
    except json.JSONDecodeError:
        meta = {}

    active_log_id = get_active_log_id(db)
    covering_cp = (
        db.query(SignedCheckpoint)
        .filter(
            (SignedCheckpoint.log_id == active_log_id)
            & (SignedCheckpoint.tree_size > record.log_index)
        )
        .order_by(desc(SignedCheckpoint.checkpoint_seq))
        .first()
    )

    all_hashes = [
        row[0]
        for row in db.query(GovernmentRecord.document_hash)
        .order_by(asc(GovernmentRecord.log_index))
        .all()
    ]

    if covering_cp and covering_cp.tree_size <= len(all_hashes):
        tree_hashes = all_hashes[: covering_cp.tree_size]
        tree_size = covering_cp.tree_size
        cp_resp: Optional[CheckpointResponse] = CheckpointResponse(
            log_id=covering_cp.log_id,
            checkpoint_seq=covering_cp.checkpoint_seq,
            tree_size=covering_cp.tree_size,
            merkle_root=covering_cp.merkle_root,
            timestamp=covering_cp.timestamp,
            checkpoint_hash=covering_cp.checkpoint_hash,
            signature_hex=covering_cp.signature_hex,
            public_key_hex=covering_cp.public_key_hex,
            signing_key_id=covering_cp.signing_key_id,
        )
    else:
        tree_hashes = all_hashes
        tree_size = len(all_hashes)
        cp_resp = None

    proof_steps = [
        MerkleProofStep(**step)
        for step in get_inclusion_proof(tree_hashes, record.log_index)
    ]

    witness_receipt: Optional[WitnessCheckpointResponse] = None
    if cp_resp is not None:
        from app.api.routes.audit import _fetch_witness_status

        settings = get_settings()
        try:
            wit_url = settings.get_witness_base_url()
            wit_data = _fetch_witness_status(wit_url, active_log_id) if wit_url else None
            raw_wit_cp = wit_data.get("latest_checkpoint") if wit_data else None
            if raw_wit_cp and raw_wit_cp.get("checkpoint_hash") == cp_resp.checkpoint_hash:
                witness_receipt = WitnessCheckpointResponse(**raw_wit_cp)
        except Exception:
            witness_receipt = None

    bundle = ProofBundleResponse(
        log_id=cp_resp.log_id if cp_resp else active_log_id,
        record_id=record.id,
        record_number=record.record_number,
        log_index=record.log_index,
        version=record.version,
        tree_size=tree_size,
        canonical_payload=ProofBundleCanonicalPayload(
            record_number=record.record_number,
            log_index=record.log_index,
            title=record.title,
            department=record.department,
            category=record.category,
            issued_by=record.issued_by,
            recipient_name=record.recipient_name or "",
            summary=record.summary,
            metadata=meta,
            previous_hash=record.previous_hash,
            record_action=record.record_action,
            version=record.version,
            parent_record_number=record.parent_record_number or "",
            commitment_salt=record.commitment_salt,
            claimed_issue_date=record.claimed_issue_date.isoformat() if record.claimed_issue_date else None,
        ),
        document_hash=record.document_hash,
        signature_hex=record.signature_hex,
        public_key_hex=record.public_key_hex,
        key_id=cp_resp.signing_key_id if cp_resp else "auth-ed25519-v1",
        authority_key_fingerprint=get_key_fingerprint(record.public_key_hex),
        merkle_proof=proof_steps,
        checkpoint=cp_resp,
        witness_receipt=witness_receipt,
        exported_at=datetime.now(timezone.utc).isoformat(),
        offline_limitations=(
            "Offline verification proves cryptographic integrity and membership in the embedded "
            "checkpoint relative to trusted public keys. It does NOT prove factual truth, legal ownership, "
            "or that no newer amendment/revocation exists after the checkpoint timestamp."
        ),
    )

    if download:
        return JSONResponse(
            content=bundle.model_dump(mode="json"),
            headers={
                "Content-Disposition": f'attachment; filename="{record.record_number}.btl-proof.json"'
            },
        )
    return bundle
