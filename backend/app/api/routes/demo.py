import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.core.config import LOCAL_HOSTS, get_settings
from app.core.database import get_db
from app.models.checkpoint import SignedCheckpoint, WitnessDeliveryQueue
from app.models.record import AuditEvent, GovernmentRecord
from app.models.user import User
from app.services.auth import ROLE_DEPARTMENT_ADMIN, require_roles
from app.services.checkpoint import get_active_log_id, set_active_log_id
from app.services.mtls import create_witness_httpx_client
from app.services.seed import seed_demo_records_if_empty
from app.services.service_auth import compute_hmac_headers

router = APIRouter(prefix="/demo", tags=["Demonstration"])

BACKUP_DIR = Path("backups")


class DemoResetRequest(BaseModel):
    confirm: str


def _post_witness_demo_epoch(witness_url: str, secret: str, new_log_id: str) -> httpx.Response:
    payload = {"new_log_id": new_log_id}
    body_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    headers = compute_hmac_headers(
        secret=secret,
        method="POST",
        path="/witness/demo-epoch",
        body_bytes=body_bytes,
    )
    headers["Content-Type"] = "application/json"
    with create_witness_httpx_client(get_settings(), timeout=5.0) as client:
        return client.post(
            f"{witness_url.rstrip('/')}/witness/demo-epoch",
            content=body_bytes,
            headers=headers,
        )


@router.get("/status")
def get_demo_status(db: Session = Depends(get_db)) -> dict:
    """Return current demonstration dataset counts and active trust epoch."""
    settings = get_settings()
    return {
        "environment": settings.APP_ENV,
        "active_log_id": get_active_log_id(db),
        "reset_allowed": settings.APP_ENV != "production",
        "records_count": db.query(GovernmentRecord).count(),
        "checkpoints_count": db.query(SignedCheckpoint).count(),
        "queue_count": db.query(WitnessDeliveryQueue).count(),
        "synthetic_data_only": True,
    }


@router.post("/reset")
def reset_demo_data(
    payload: DemoResetRequest,
    _current_user: User = Depends(require_roles(ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """
    Safely coordinate a local-only demo trust epoch reset:
    1. Refuses in production or when Witness URL is remote (non-local).
    2. Fails closed if the local Witness cannot back up & initialize the new epoch.
    3. Preserves all prior Witness checkpoints under the previous log_id.
    4. Backs up Authority records/checkpoints before resetting and re-seeding.
    """
    settings = get_settings()
    if settings.APP_ENV == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo reset is disabled in production environments.",
        )

    witness_url = settings.get_witness_base_url()
    witness_host = (urlparse(witness_url).hostname or "").lower()
    if witness_host not in LOCAL_HOSTS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Coordinated demo reset is forbidden for remote Witness hosts.",
        )

    if payload.confirm != "RESET_DEMO_DATA":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit confirmation string 'RESET_DEMO_DATA' is required.",
        )

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    new_log_id = f"bharat-trust-log-demo-{ts}"

    # Step 1: Coordinate with local Witness FIRST (fail closed if unreachable or rejected)
    try:
        wit_resp = _post_witness_demo_epoch(
            witness_url, settings.get_witness_shared_secret(), new_log_id
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Fail-closed: local Witness unreachable during reset ({exc}). Authority DB unchanged.",
        )

    if wit_resp.status_code not in (200, 201):
        try:
            err_detail = wit_resp.json().get("detail", wit_resp.text)
        except Exception:
            err_detail = f"HTTP {wit_resp.status_code}"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Fail-closed: Witness rejected demo epoch ({err_detail}). Authority DB unchanged.",
        )

    wit_data = wit_resp.json()

    # Step 2: Back up Authority records & checkpoints before modifying Authority DB
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_path = BACKUP_DIR / f"demo_backup_{ts}.json"

    records = db.query(GovernmentRecord).order_by(asc(GovernmentRecord.log_index)).all()
    checkpoints = db.query(SignedCheckpoint).order_by(asc(SignedCheckpoint.checkpoint_seq)).all()

    backup_payload = {
        "backed_up_at": ts,
        "previous_log_id": get_active_log_id(db),
        "new_log_id": new_log_id,
        "records": [
            {
                "record_number": r.record_number,
                "log_index": r.log_index,
                "title": r.title,
                "department": r.department,
                "category": r.category,
                "document_hash": r.document_hash,
                "record_action": r.record_action,
            }
            for r in records
        ],
        "checkpoints": [
            {
                "log_id": c.log_id,
                "checkpoint_seq": c.checkpoint_seq,
                "tree_size": c.tree_size,
                "merkle_root": c.merkle_root,
                "timestamp": c.timestamp,
            }
            for c in checkpoints
        ],
    }
    backup_path.write_text(json.dumps(backup_payload, indent=2), encoding="utf-8")

    # Step 3: Reset Authority tables and switch active_log_id to new_log_id
    db.query(WitnessDeliveryQueue).delete()
    db.query(SignedCheckpoint).delete()
    db.query(AuditEvent).delete()
    db.query(GovernmentRecord).delete()
    db.commit()

    set_active_log_id(db, new_log_id)
    seeded_count = seed_demo_records_if_empty(db)

    return {
        "status": "reset_complete",
        "new_log_id": new_log_id,
        "backup_file": str(backup_path),
        "witness_backup_file": wit_data.get("witness_backup_file"),
        "preserved_witness_checkpoints": wit_data.get("preserved_checkpoints", 0),
        "backed_up_records": len(records),
        "seeded_records": seeded_count,
    }
