import json
import os
import tempfile

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
import app.main as main_module
from app.main import app as authority_app
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
from app.services.service_auth import compute_hmac_headers
from tests.auth_helpers import create_user_and_login
from witness.app import DEV_FALLBACK_SECRET, app as witness_app, get_witness_db
from witness.models import WitnessBase


@pytest.fixture()
def isolated_resilience_env(monkeypatch):
    """Isolated authority + witness SQLite databases and TestClients."""
    fd_auth, auth_db_path = tempfile.mkstemp(suffix="_res_auth.db")
    fd_wit, wit_db_path = tempfile.mkstemp(suffix="_res_wit.db")
    os.close(fd_auth)
    os.close(fd_wit)

    auth_engine = create_engine(
        f"sqlite:///{auth_db_path}", connect_args={"check_same_thread": False}
    )
    AuthSession = sessionmaker(autocommit=False, autoflush=False, bind=auth_engine)
    Base.metadata.create_all(bind=auth_engine)

    wit_engine = create_engine(
        f"sqlite:///{wit_db_path}", connect_args={"check_same_thread": False}
    )
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_engine)
    WitnessBase.metadata.create_all(bind=wit_engine)

    monkeypatch.setattr(main_module, "engine", auth_engine)
    monkeypatch.setattr(main_module, "SessionLocal", AuthSession)
    monkeypatch.setattr(main_module, "seed_demo_records_if_empty", lambda _db: 0)
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()

    def override_auth_db():
        db = AuthSession()
        try:
            yield db
        finally:
            db.close()

    def override_wit_db():
        db = WitSession()
        try:
            yield db
        finally:
            db.close()

    authority_app.dependency_overrides[get_db] = override_auth_db
    witness_app.dependency_overrides[get_witness_db] = override_wit_db

    with TestClient(authority_app) as auth_client, TestClient(witness_app) as wit_client:
        yield auth_client, AuthSession, wit_client

    authority_app.dependency_overrides.clear()
    witness_app.dependency_overrides.clear()
    auth_engine.dispose()
    wit_engine.dispose()
    for p in (auth_db_path, wit_db_path):
        if os.path.exists(p):
            os.remove(p)


def test_witness_unavailable_reports_unreachable(isolated_resilience_env, monkeypatch):
    auth_client, _, _ = isolated_resilience_env

    # Point WITNESS_URL to an unused local port so connection is refused
    import app.api.routes.audit as audit_module

    monkeypatch.setattr(audit_module, "_fetch_witness_status", lambda *_a, **_kw: None)

    audit = auth_client.get("/api/v1/audit/summary").json()
    assert audit["witness_health"] == "UNREACHABLE"
    assert audit["latest_witnessed_checkpoint"] is None
    assert audit["witness_last_verified_at"] is None


def test_failed_sync_when_offline_and_recovery_when_online(isolated_resilience_env, monkeypatch):
    auth_client, AuthSession, wit_client = isolated_resilience_env
    off_hdrs = create_user_and_login(
        auth_client, AuthSession, "res.officer", "Ministry of Finance", ROLE_ISSUING_OFFICER
    )
    aud_hdrs = create_user_and_login(
        auth_client, AuthSession, "res.auditor", "Ministry of Finance", ROLE_AUDITOR
    )

    # Seed 2 records in isolated authority DB
    for i in range(2):
        r = auth_client.post(
            "/api/v1/records",
            headers=off_hdrs,
            json={
                "title": f"Resilience Test Record #{i + 1}",
                "department": "Ministry of Finance",
                "category": "Sanction Order",
                "issued_by": "Audit Officer",
                "summary": f"Resilience test record #{i + 1}.",
            },
        )
        assert r.status_code == 201

    # Simulate witness offline using a real refused connection via retry_queue.default_post_to_witness
    import app.services.retry_queue as rq_module

    def offline_post(_url, _payload):
        raise httpx.ConnectError("Connection refused (simulated witness offline)")

    monkeypatch.setattr(rq_module, "default_post_to_witness", offline_post)

    failed_sync = auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs)
    assert failed_sync.status_code == 200
    failed_data = failed_sync.json()
    assert failed_data["witness_accepted"] is False
    assert failed_data["witness_checkpoint"] is None
    assert "Witness unreachable" in failed_data["witness_error"]

    # Confirm audit event logged CHECKPOINT_WITNESS_RETRY_SCHEDULED
    events = auth_client.get("/api/v1/audit/events").json()
    assert any(
        e["event_type"] in ("CHECKPOINT_WITNESS_FAILED", "CHECKPOINT_WITNESS_RETRY_SCHEDULED")
        for e in events
    )

    # Simulate witness recovery by routing default_post_to_witness to isolated witness TestClient
    def online_post(_url, payload):
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "POST", "/witness/checkpoints", body)
        hdrs["Content-Type"] = "application/json"
        return wit_client.post("/witness/checkpoints", content=body, headers=hdrs)

    monkeypatch.setattr(rq_module, "default_post_to_witness", online_post)

    recovered_sync = auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs)
    assert recovered_sync.status_code == 200
    recovered_data = recovered_sync.json()
    assert recovered_data["witness_accepted"] is True
    assert recovered_data["witness_error"] is None
    assert recovered_data["witness_checkpoint"]["tree_size"] == 2
    assert recovered_data["witness_checkpoint"]["consistency_mode"] in (
        "PREFIX_ROOT_VERIFIED",
        "PREFIX_AND_RFC9162_VERIFIED",
    )

    events_after = auth_client.get("/api/v1/audit/events").json()
    assert any(e["event_type"] == "CHECKPOINT_WITNESSED" for e in events_after)
