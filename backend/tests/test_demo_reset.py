import json
import os
import tempfile
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.core.database import Base, get_db
import app.main as main_module
from app.main import app as authority_app
import app.api.routes.demo as demo_module
import app.api.routes.audit as audit_module
from app.models.checkpoint import SignedCheckpoint, WitnessDeliveryQueue
from app.models.record import GovernmentRecord
from app.services.checkpoint import issue_signed_checkpoint
from app.services.auth import ROLE_AUDITOR, ROLE_DEPARTMENT_ADMIN, ROLE_ISSUING_OFFICER
import app.services.retry_queue as rq_module
from app.services.service_auth import compute_hmac_headers
from tests.auth_helpers import create_user_and_login
from witness.app import DEV_FALLBACK_SECRET, app as witness_app, get_witness_db
import witness.app as witness_app_module
from witness.models import WitnessBase, WitnessedCheckpoint


@pytest.fixture()
def paired_demo_env(monkeypatch, tmp_path):
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()
    fd_auth, auth_db_path = tempfile.mkstemp(suffix="_p8_auth.db")
    fd_wit, wit_db_path = tempfile.mkstemp(suffix="_p8_wit.db")
    os.close(fd_auth)
    os.close(fd_wit)

    auth_engine = create_engine(f"sqlite:///{auth_db_path}", connect_args={"check_same_thread": False})
    AuthSession = sessionmaker(autocommit=False, autoflush=False, bind=auth_engine)
    Base.metadata.create_all(bind=auth_engine)

    wit_engine = create_engine(f"sqlite:///{wit_db_path}", connect_args={"check_same_thread": False})
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_engine)
    WitnessBase.metadata.create_all(bind=wit_engine)

    monkeypatch.setattr(main_module, "engine", auth_engine)
    monkeypatch.setattr(main_module, "SessionLocal", AuthSession)
    monkeypatch.setattr(main_module, "seed_demo_records_if_empty", lambda _db: 0)
    monkeypatch.setattr(main_module, "seed_demo_users_if_empty", lambda _db: 0)
    monkeypatch.setattr(demo_module, "BACKUP_DIR", tmp_path / "auth_backups")
    monkeypatch.setattr(witness_app_module, "WITNESS_BACKUP_DIR", tmp_path / "wit_backups")

    def _auth_gen():
        db = AuthSession()
        try:
            yield db
        finally:
            db.close()

    def _wit_gen():
        db = WitSession()
        try:
            yield db
        finally:
            db.close()

    authority_app.dependency_overrides[get_db] = _auth_gen
    witness_app.dependency_overrides[get_witness_db] = _wit_gen

    with TestClient(authority_app) as auth_client, TestClient(witness_app) as wit_client:
        # Wire Authority -> isolated Witness TestClient for checkpoints, audit, and demo epoch
        def _post_cp(_url, payload):
            body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "POST", "/witness/checkpoints", body)
            hdrs["Content-Type"] = "application/json"
            return wit_client.post("/witness/checkpoints", content=body, headers=hdrs)

        def _post_epoch(_url, secret, new_log_id):
            body = json.dumps({"new_log_id": new_log_id}, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            hdrs = compute_hmac_headers(secret, "POST", "/witness/demo-epoch", body)
            hdrs["Content-Type"] = "application/json"
            return wit_client.post("/witness/demo-epoch", content=body, headers=hdrs)

        def _fetch_status(_url, log_id=None):
            hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")
            params = {"log_id": log_id} if log_id else None
            r = wit_client.get("/witness/status", headers=hdrs, params=params)
            return r.json() if r.status_code == 200 else None

        monkeypatch.setattr(rq_module, "default_post_to_witness", _post_cp)
        monkeypatch.setattr(demo_module, "_post_witness_demo_epoch", _post_epoch)
        monkeypatch.setattr(audit_module, "_fetch_witness_status", _fetch_status)

        yield auth_client, AuthSession, wit_client, WitSession, tmp_path

    authority_app.dependency_overrides.clear()
    witness_app.dependency_overrides.clear()
    auth_engine.dispose()
    wit_engine.dispose()
    for p in (auth_db_path, wit_db_path):
        if os.path.exists(p):
            os.remove(p)


def _issue_records_and_sync(auth_client: TestClient, AuthSession, count: int):
    off_hdrs = create_user_and_login(auth_client, AuthSession, "p8.off", "Ministry of Finance", ROLE_ISSUING_OFFICER)
    adm_hdrs = create_user_and_login(auth_client, AuthSession, "p8.adm", "Ministry of Finance", ROLE_DEPARTMENT_ADMIN)
    for i in range(count):
        r = auth_client.post(
            "/api/v1/records",
            headers=off_hdrs,
            json={
                "title": f"Phase 8 Record #{i + 1}",
                "department": "Ministry of Finance",
                "category": "Certificate",
                "issued_by": "Demo Officer",
                "summary": f"Synthetic record #{i + 1}.",
            },
        )
        assert r.status_code == 201
    sync = auth_client.post("/api/v1/checkpoints/sync", headers=adm_hdrs).json()
    assert sync["witness_accepted"] is True
    return off_hdrs, adm_hdrs


def test_authority_only_reset_rejected_as_rollback(paired_demo_env):
    auth_client, AuthSession, wit_client, _, _ = paired_demo_env
    off_hdrs, adm_hdrs = _issue_records_and_sync(auth_client, AuthSession, 3)

    # Simulate unsafe Authority-only reset (clearing Authority DB without new epoch)
    db = AuthSession()
    db.query(WitnessDeliveryQueue).delete()
    db.query(SignedCheckpoint).delete()
    db.query(GovernmentRecord).delete()
    db.commit()
    db.close()

    # Re-issue 1 record and attempt sync under same default log_id -> Witness MUST reject!
    auth_client.post(
        "/api/v1/records",
        headers=off_hdrs,
        json={
            "title": "Post-Unsafe-Reset Record",
            "department": "Ministry of Finance",
            "category": "Certificate",
            "issued_by": "Demo Officer",
            "summary": "Should trigger rollback protection.",
        },
    )
    sync_res = auth_client.post("/api/v1/checkpoints/sync", headers=adm_hdrs).json()
    assert sync_res["witness_accepted"] is False
    assert sync_res["delivery_status"] == "FAILED"

    audit = auth_client.get("/api/v1/audit/summary").json()
    assert audit["integrity_status"] == "COMPROMISED"
    assert any(a["alert_type"] == "ROLLBACK_DETECTED" for a in audit["integrity_alerts"])


def test_safe_paired_demo_reset_preserves_history_and_backs_up(paired_demo_env):
    auth_client, AuthSession, _, WitSession, tmp_path = paired_demo_env
    _, adm_hdrs = _issue_records_and_sync(auth_client, AuthSession, 2)

    # Missing confirmation -> 400
    assert auth_client.post("/api/v1/demo/reset", headers=adm_hdrs, json={"confirm": "NO"}).status_code == 400

    # Coordinated local reset
    res = auth_client.post("/api/v1/demo/reset", headers=adm_hdrs, json={"confirm": "RESET_DEMO_DATA"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "reset_complete"
    assert data["new_log_id"].startswith("bharat-trust-log-demo-")
    assert data["backed_up_records"] == 2
    assert data["seeded_records"] == 6
    assert data["preserved_witness_checkpoints"] == 1
    assert Path(data["backup_file"]).exists()
    assert Path(data["witness_backup_file"]).exists()

    # Verify old Witness checkpoint was NOT deleted
    wdb = WitSession()
    assert wdb.query(WitnessedCheckpoint).count() == 1
    wdb.close()

    # Sync under new epoch -> succeeds & receipt verified
    sync2 = auth_client.post("/api/v1/checkpoints/sync", headers=adm_hdrs).json()
    assert sync2["witness_accepted"] is True
    audit = auth_client.get("/api/v1/audit/summary").json()
    assert audit["integrity_status"] == "HEALTHY"
    assert audit["witness_receipt_verified"] is True


def test_demo_reset_refused_in_production_and_for_remote_witness(paired_demo_env, monkeypatch):
    auth_client, AuthSession, _, _, _ = paired_demo_env
    adm_hdrs = create_user_and_login(auth_client, AuthSession, "p8.adm.prod", "Ministry of Finance", ROLE_DEPARTMENT_ADMIN)

    # 1. Production mode -> 403
    monkeypatch.setattr(demo_module, "get_settings", lambda: Settings(APP_ENV="production"))
    assert auth_client.post("/api/v1/demo/reset", headers=adm_hdrs, json={"confirm": "RESET_DEMO_DATA"}).status_code == 403

    # 2. Remote Witness URL -> 403
    monkeypatch.setattr(
        demo_module,
        "get_settings",
        lambda: Settings(
            APP_ENV="development",
            WITNESS_BASE_URL="https://remote-witness.example.gov.in",
        ),
    )
    resp = auth_client.post("/api/v1/demo/reset", headers=adm_hdrs, json={"confirm": "RESET_DEMO_DATA"})
    assert resp.status_code == 403
    assert "remote witness" in resp.json()["detail"].lower()


def test_demo_reset_fails_closed_when_witness_unavailable_or_rejects(paired_demo_env, monkeypatch):
    auth_client, AuthSession, _, _, _ = paired_demo_env
    _, adm_hdrs = _issue_records_and_sync(auth_client, AuthSession, 2)

    # Witness unreachable -> 503 and Authority records untouched
    monkeypatch.setattr(
        demo_module,
        "_post_witness_demo_epoch",
        lambda _u, _s, _id: (_ for _ in ()).throw(httpx.ConnectError("Witness down")),
    )
    resp = auth_client.post("/api/v1/demo/reset", headers=adm_hdrs, json={"confirm": "RESET_DEMO_DATA"})
    assert resp.status_code == 503

    db = AuthSession()
    assert db.query(GovernmentRecord).count() == 2
    db.close()

    # Witness rejects (e.g. 403 in production) -> 503 and Authority records untouched
    monkeypatch.setenv("WITNESS_ENV", "production")
    class _ErrResp:
        status_code = 403
        text = "Forbidden"
        def json(self):
            return {"detail": "Demo epoch initialization is disabled in production."}

    monkeypatch.setattr(demo_module, "_post_witness_demo_epoch", lambda _u, _s, _id: _ErrResp())
    resp2 = auth_client.post("/api/v1/demo/reset", headers=adm_hdrs, json={"confirm": "RESET_DEMO_DATA"})
    assert resp2.status_code == 503
    monkeypatch.delenv("WITNESS_ENV", raising=False)


def test_retry_queue_recovery_after_epoch_reset(paired_demo_env, monkeypatch):
    auth_client, AuthSession, wit_client, _, _ = paired_demo_env
    _, adm_hdrs = _issue_records_and_sync(auth_client, AuthSession, 1)

    assert auth_client.post("/api/v1/demo/reset", headers=adm_hdrs, json={"confirm": "RESET_DEMO_DATA"}).status_code == 200

    # Simulate Witness offline after reset -> checkpoint queued as RETRYING
    saved_post = rq_module.default_post_to_witness
    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, _p: (_ for _ in ()).throw(httpx.ConnectError("Offline")),
    )
    offline_sync = auth_client.post("/api/v1/checkpoints/sync", headers=adm_hdrs).json()
    assert offline_sync["witness_accepted"] is False
    assert offline_sync["delivery_status"] == "RETRYING"

    # Witness recovers -> manual retry delivers under new epoch
    monkeypatch.setattr(rq_module, "default_post_to_witness", saved_post)
    retry_res = auth_client.post("/api/v1/checkpoints/retry", headers=adm_hdrs).json()
    assert retry_res["witnessed"] == 1
    assert retry_res["pending_remaining"] == 0
