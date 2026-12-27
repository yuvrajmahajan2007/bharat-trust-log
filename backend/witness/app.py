import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Generator, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import asc, create_engine, desc
from sqlalchemy.orm import Session, sessionmaker

from app.services.crypto import get_key_fingerprint
from app.services.mtls import (
    build_witness_ssl_context,
    validate_peer_cert_dict_identity,
    verify_proxy_forwarded_mtls_headers,
)
from app.services.service_auth import verify_hmac_headers_persistent
from witness.crypto import (
    get_trusted_authority_public_key_hex,
    get_witness_key_fingerprint,
    get_witness_public_key_hex,
)
from witness.models import WitnessAlert, WitnessBase, WitnessUsedNonce, WitnessedCheckpoint
from witness.service import CheckpointSubmission, process_checkpoint_submission

WITNESS_DATABASE_URL = os.getenv("WITNESS_DATABASE_URL", "sqlite:///./witness/witness.db")
WITNESS_ENV = os.getenv("WITNESS_ENV", "development")
WITNESS_NONCE_TTL_SECONDS = int(os.getenv("WITNESS_NONCE_TTL_SECONDS", "300"))
DEV_FALLBACK_SECRET = "btl-dev-witness-shared-secret-change-in-prod"

connect_args = {"check_same_thread": False} if WITNESS_DATABASE_URL.startswith("sqlite") else {}
witness_engine = create_engine(WITNESS_DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
WitnessSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=witness_engine)


def get_witness_db() -> Generator[Session, None, None]:
    db = WitnessSessionLocal()
    try:
        yield db
    finally:
        db.close()


def _get_witness_shared_secret() -> str:
    secret = os.getenv("WITNESS_SHARED_SECRET", "").strip()
    if secret:
        return secret
    env = os.getenv("WITNESS_ENV", WITNESS_ENV).strip().lower()
    if env in {"development", "dev", "local", "test"}:
        return DEV_FALLBACK_SECRET
    raise RuntimeError(
        "WITNESS_SHARED_SECRET must be explicitly set outside local/development environments."
    )


def _is_witness_mtls_required() -> bool:
    env = os.getenv("WITNESS_ENV", WITNESS_ENV).strip().lower()
    explicit = os.getenv("WITNESS_MTLS_REQUIRED", "").strip().lower()
    if explicit in {"1", "true", "yes"}:
        return True
    if explicit in {"0", "false", "no"} and env != "production":
        return False
    return env == "production"


def _verify_witness_mtls(request: Request) -> None:
    """
    Enforce mTLS client certificate & identity validation when WITNESS_MTLS_REQUIRED=true
    or WITNESS_ENV=production. Supports direct TLS peer certs or authenticated proxy headers.
    """
    if not _is_witness_mtls_required():
        return

    trusted_identity = os.getenv("TRUSTED_AUTHORITY_CERT_IDENTITY", "").strip()
    if not trusted_identity:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="TRUSTED_AUTHORITY_CERT_IDENTITY must be configured when mTLS is required.",
        )

    trust_proxy = os.getenv("WITNESS_TRUST_PROXY_MTLS_HEADERS", "false").strip().lower() in {"1", "true", "yes"}
    if trust_proxy:
        proxy_secret = os.getenv("WITNESS_PROXY_SHARED_SECRET", "")
        ok, code, reason = verify_proxy_forwarded_mtls_headers(
            headers=request.headers,
            expected_proxy_secret=proxy_secret,
            expected_authority_identity=trusted_identity,
        )
        if not ok:
            raise HTTPException(status_code=code, detail=reason)
        return

    tls_ext = request.scope.get("extensions", {}).get("tls") or {}
    peercert = tls_ext.get("peercert") or request.scope.get("client_cert")
    if not peercert:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="mTLS client certificate is required.",
        )
    ok, reason = validate_peer_cert_dict_identity(peercert, trusted_identity)
    if not ok:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reason)


async def require_service_auth(
    request: Request,
    db: Session = Depends(get_witness_db),
) -> bytes:
    """Verify mTLS client identity (when enabled) AND HMAC-SHA256 + persistent DB nonce replay protection."""
    _verify_witness_mtls(request)
    body = await request.body()
    secret = _get_witness_shared_secret()
    ok, code, reason = verify_hmac_headers_persistent(
        db=db,
        nonce_model=WitnessUsedNonce,
        secret=secret,
        method=request.method,
        path=request.url.path,
        body_bytes=body,
        timestamp_hdr=request.headers.get("X-BTL-Timestamp"),
        nonce_hdr=request.headers.get("X-BTL-Nonce"),
        signature_hdr=request.headers.get("X-BTL-Signature"),
        max_skew_seconds=WITNESS_NONCE_TTL_SECONDS,
    )
    if not ok:
        raise HTTPException(status_code=code, detail=reason)
    return body


@asynccontextmanager
async def lifespan(_: FastAPI):
    WitnessBase.metadata.create_all(bind=witness_engine)
    yield


app = FastAPI(
    title="Bharat Trust Log — Independent Witness Service",
    version="2.0.0",
    description=(
        "Independent witness service with its own Ed25519 identity, separate database, "
        "HMAC-SHA256 service authentication, and signed checkpoint acceptance receipts."
    ),
    lifespan=lifespan,
)


def _format_witnessed(cp: WitnessedCheckpoint) -> dict:
    return {
        "id": cp.id,
        "log_id": cp.log_id,
        "checkpoint_seq": cp.checkpoint_seq,
        "tree_size": cp.tree_size,
        "merkle_root": cp.merkle_root,
        "timestamp": cp.timestamp,
        "checkpoint_hash": cp.checkpoint_hash,
        "consistency_mode": cp.consistency_mode,
        "accepted_at": cp.accepted_at_iso,
        "receipt_hash": cp.receipt_hash,
        "witness_signature_hex": cp.witness_signature_hex,
        "witness_public_key_hex": cp.witness_public_key_hex,
        "witness_key_fingerprint": get_key_fingerprint(cp.witness_public_key_hex),
    }


@app.get("/health")
def witness_health() -> dict:
    auth_pub = get_trusted_authority_public_key_hex()
    return {
        "status": "healthy",
        "service": "bharat-trust-log-witness",
        "environment": WITNESS_ENV,
        "witness_key_fingerprint": get_witness_key_fingerprint(),
        "trusted_authority_fingerprint": get_key_fingerprint(auth_pub) if auth_pub else None,
    }


@app.post("/witness/checkpoints", status_code=status.HTTP_201_CREATED)
def submit_checkpoint(
    payload: CheckpointSubmission,
    _body: bytes = Depends(require_service_auth),
    db: Session = Depends(get_witness_db),
) -> dict:
    witnessed = process_checkpoint_submission(db, payload)
    return _format_witnessed(witnessed)


@app.get("/witness/latest")
def get_latest_witnessed(db: Session = Depends(get_witness_db)) -> dict:
    latest = (
        db.query(WitnessedCheckpoint)
        .order_by(desc(WitnessedCheckpoint.checkpoint_seq))
        .first()
    )
    if not latest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No witnessed checkpoints yet")
    return _format_witnessed(latest)


@app.get("/witness/status")
def get_witness_status(
    log_id: Optional[str] = Query(default=None),
    _body: bytes = Depends(require_service_auth),
    db: Session = Depends(get_witness_db),
) -> dict:
    cp_query = db.query(WitnessedCheckpoint)
    if log_id:
        cp_query = cp_query.filter(WitnessedCheckpoint.log_id == log_id)
    latest = cp_query.order_by(desc(WitnessedCheckpoint.checkpoint_seq)).first()
    total = db.query(WitnessedCheckpoint).count()
    alerts = db.query(WitnessAlert).order_by(desc(WitnessAlert.created_at)).limit(20).all()
    auth_pub = get_trusted_authority_public_key_hex()
    return {
        "status": "ONLINE",
        "witness_public_key_hex": get_witness_public_key_hex(),
        "witness_key_fingerprint": get_witness_key_fingerprint(),
        "trusted_authority_fingerprint": get_key_fingerprint(auth_pub) if auth_pub else None,
        "total_witnessed": total,
        "latest_checkpoint": _format_witnessed(latest) if latest else None,
        "alerts": [
            {
                "severity": a.severity,
                "alert_type": a.alert_type,
                "message": a.message,
                "checkpoint_seq": a.checkpoint_seq,
                "tree_size": a.tree_size,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts
        ],
    }


class DemoEpochRequest(BaseModel):
    new_log_id: str


WITNESS_BACKUP_DIR = Path("witness/backups")


@app.post("/witness/demo-epoch")
def start_demo_epoch(
    payload: DemoEpochRequest,
    _body: bytes = Depends(require_service_auth),
    db: Session = Depends(get_witness_db),
) -> dict:
    """
    Local-dev-only demo epoch registration.
    Never deletes existing witnessed checkpoints; writes a full JSON backup and
    records a new DEMO_EPOCH_STARTED audit entry. Refused in production.
    """
    if os.getenv("WITNESS_ENV", WITNESS_ENV) == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo epoch initialization is disabled in production.",
        )

    WITNESS_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = WITNESS_BACKUP_DIR / f"witness_backup_{ts}.json"

    checkpoints = (
        db.query(WitnessedCheckpoint)
        .order_by(asc(WitnessedCheckpoint.accepted_at))
        .all()
    )
    alerts = db.query(WitnessAlert).order_by(asc(WitnessAlert.created_at)).all()
    backup_data = {
        "backed_up_at": ts,
        "new_log_id": payload.new_log_id,
        "preserved_checkpoints_count": len(checkpoints),
        "checkpoints": [_format_witnessed(c) for c in checkpoints],
        "alerts": [
            {
                "severity": a.severity,
                "alert_type": a.alert_type,
                "log_id": a.log_id,
                "message": a.message,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts
        ],
    }
    backup_path.write_text(json.dumps(backup_data, indent=2), encoding="utf-8")

    db.add(
        WitnessAlert(
            severity="INFO",
            alert_type="DEMO_EPOCH_STARTED",
            log_id=payload.new_log_id,
            message=(
                f"Local demo epoch '{payload.new_log_id}' initialized. "
                f"Preserved {len(checkpoints)} prior witnessed checkpoints."
            ),
        )
    )
    db.commit()

    return {
        "status": "epoch_initialized",
        "new_log_id": payload.new_log_id,
        "preserved_checkpoints": len(checkpoints),
        "witness_backup_file": str(backup_path),
    }
