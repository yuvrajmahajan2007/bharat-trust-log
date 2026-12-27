from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.checkpoint import SignedCheckpoint, WitnessDeliveryQueue
from app.models.record import GovernmentRecord
from app.models.user import User
from app.schemas.record import CheckpointResponse, DeliveryQueueItemResponse
from app.services.auth import ROLE_AUDITOR, ROLE_DEPARTMENT_ADMIN, require_roles
from app.services.checkpoint import issue_signed_checkpoint
from app.services.retry_queue import enqueue_checkpoint, process_pending_queue

router = APIRouter(prefix="/checkpoints", tags=["Checkpoints"])


def _to_cp_response(cp: SignedCheckpoint) -> CheckpointResponse:
    return CheckpointResponse(
        log_id=cp.log_id,
        checkpoint_seq=cp.checkpoint_seq,
        tree_size=cp.tree_size,
        merkle_root=cp.merkle_root,
        timestamp=cp.timestamp,
        checkpoint_hash=cp.checkpoint_hash,
        signature_hex=cp.signature_hex,
        public_key_hex=cp.public_key_hex,
        signing_key_id=cp.signing_key_id,
    )


def _to_queue_response(item: WitnessDeliveryQueue) -> DeliveryQueueItemResponse:
    return DeliveryQueueItemResponse(
        id=item.id,
        checkpoint_seq=item.checkpoint_seq,
        tree_size=item.tree_size,
        merkle_root=item.merkle_root,
        delivery_status=item.delivery_status,
        attempt_count=item.attempt_count,
        max_attempts=item.max_attempts,
        next_retry_at=item.next_retry_at,
        last_attempt_at=item.last_attempt_at,
        witnessed_at=item.witnessed_at,
        last_error=item.last_error,
        created_at=item.created_at,
    )


@router.get("", response_model=List[CheckpointResponse])
def list_checkpoints(db: Session = Depends(get_db)) -> List[CheckpointResponse]:
    """List signed authority checkpoints in ascending checkpoint_seq order."""
    cps = db.query(SignedCheckpoint).order_by(asc(SignedCheckpoint.checkpoint_seq)).limit(100).all()
    return [_to_cp_response(cp) for cp in cps]


@router.get("/latest", response_model=CheckpointResponse)
def get_latest_checkpoint(db: Session = Depends(get_db)) -> CheckpointResponse:
    """Return the latest signed authority checkpoint."""
    cp = db.query(SignedCheckpoint).order_by(desc(SignedCheckpoint.checkpoint_seq)).first()
    if not cp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No signed checkpoints issued yet.",
        )
    return _to_cp_response(cp)


@router.get("/queue", response_model=List[DeliveryQueueItemResponse])
def list_delivery_queue(db: Session = Depends(get_db)) -> List[DeliveryQueueItemResponse]:
    """List persistent witness delivery queue items in reverse chronological order."""
    items = (
        db.query(WitnessDeliveryQueue)
        .order_by(desc(WitnessDeliveryQueue.checkpoint_seq))
        .limit(50)
        .all()
    )
    return [_to_queue_response(i) for i in items]


@router.post("/sync")
def issue_and_witness_checkpoint(
    _current_user: User = Depends(require_roles(ROLE_AUDITOR, ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Issue a new signed authority checkpoint, enqueue it, and attempt immediate witness delivery."""
    cp = issue_signed_checkpoint(db)
    leaf_hashes = [
        row[0]
        for row in db.query(GovernmentRecord.document_hash)
        .order_by(asc(GovernmentRecord.log_index))
        .all()
    ]

    item = enqueue_checkpoint(db, cp, leaf_hashes)
    summary = process_pending_queue(db, force_all=True)
    db.refresh(item)

    return {
        "authority_checkpoint": _to_cp_response(cp).model_dump(),
        "witness_accepted": item.delivery_status == "WITNESSED",
        "delivery_status": item.delivery_status,
        "witness_checkpoint": summary["last_witness_data"] if item.delivery_status == "WITNESSED" else None,
        "witness_error": item.last_error,
        "queue_item": _to_queue_response(item).model_dump(mode="json"),
    }


@router.post("/retry")
def retry_pending_checkpoints(
    _current_user: User = Depends(require_roles(ROLE_AUDITOR, ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Manually trigger ordered retry of all pending, retrying, or failed checkpoints."""
    result = process_pending_queue(db, force_all=True)
    pending_remaining = (
        db.query(WitnessDeliveryQueue)
        .filter(WitnessDeliveryQueue.delivery_status.in_(("PENDING", "RETRYING", "FAILED")))
        .count()
    )
    return {
        "attempted": result["attempted"],
        "witnessed": result["witnessed"],
        "pending_remaining": pending_remaining,
    }
