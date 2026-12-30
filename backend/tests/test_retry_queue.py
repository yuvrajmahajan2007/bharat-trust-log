import json
import os
import tempfile
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
import app.main as main_module
from app.main import app as authority_app
from app.models.checkpoint import WitnessDeliveryQueue
from app.services.checkpoint import issue_signed_checkpoint
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
from app.services.retry_queue import enqueue_checkpoint, process_pending_queue, utc_now
import app.services.retry_queue as rq_module
from app.services.service_auth import compute_hmac_headers
from tests.auth_helpers import create_user_and_login
from witness.app import DEV_FALLBACK_SECRET, app as witness_app, get_witness_db
from witness.models import WitnessBase, WitnessedCheckpoint


def _auth_wit_post(wit_client: TestClient, payload: dict):
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "POST", "/witness/checkpoints", body)
    hdrs["Content-Type"] = "application/json"
    return wit_client.post("/witness/checkpoints", content=body, headers=hdrs)


@pytest.fixture()
def isolated_queue_env(monkeypatch):
    """Isolated authority + witness SQLite databases and TestClients."""
    fd_auth, auth_db_path = tempfile.mkstemp(suffix="_q_auth.db")
    fd_wit, wit_db_path = tempfile.mkstemp(suffix="_q_wit.db")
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
    import app.api.routes.audit as audit_module

    monkeypatch.setattr(audit_module, "_fetch_witness_status", lambda *_a, **_kw: None)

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
        yield auth_client, AuthSession, wit_client, WitSession, auth_db_path, auth_engine

    authority_app.dependency_overrides.clear()
    witness_app.dependency_overrides.clear()
    auth_engine.dispose()
    wit_engine.dispose()
    for p in (auth_db_path, wit_db_path):
        if os.path.exists(p):
            os.remove(p)


def _seed_record(auth_client: TestClient, idx: int, headers: dict) -> str:
    r = auth_client.post(
        "/api/v1/records",
        headers=headers,
        json={
            "title": f"Queue Test Record #{idx}",
            "department": "Ministry of Finance",
            "category": "Sanction Order",
            "issued_by": "Controller",
            "summary": f"Queue test summary #{idx}.",
        },
    )
    assert r.status_code == 201
    return r.json()["document_hash"]


def test_witness_offline_with_pending_checkpoint(isolated_queue_env, monkeypatch):
    auth_client, AuthSession, _, _, _, _ = isolated_queue_env
    off_hdrs = create_user_and_login(auth_client, AuthSession, "q.off1", "Ministry of Finance", ROLE_ISSUING_OFFICER)
    aud_hdrs = create_user_and_login(auth_client, AuthSession, "q.aud1", "Ministry of Finance", ROLE_AUDITOR)
    _seed_record(auth_client, 1, off_hdrs)

    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, _p: (_ for _ in ()).throw(httpx.ConnectError("Witness offline")),
    )

    resp = auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs).json()
    assert resp["witness_accepted"] is False
    assert resp["delivery_status"] == "RETRYING"
    assert resp["queue_item"]["attempt_count"] == 1
    assert "Witness unreachable" in resp["witness_error"]

    queue = auth_client.get("/api/v1/checkpoints/queue").json()
    assert len(queue) == 1
    assert queue[0]["delivery_status"] == "RETRYING"


def test_automatic_delivery_after_witness_recovery(isolated_queue_env, monkeypatch):
    auth_client, AuthSession, wit_client, _, _, _ = isolated_queue_env
    off_hdrs = create_user_and_login(auth_client, AuthSession, "q.off2", "Ministry of Finance", ROLE_ISSUING_OFFICER)
    aud_hdrs = create_user_and_login(auth_client, AuthSession, "q.aud2", "Ministry of Finance", ROLE_AUDITOR)
    _seed_record(auth_client, 1, off_hdrs)

    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, _p: (_ for _ in ()).throw(httpx.ConnectError("Witness offline")),
    )
    assert auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs).json()["delivery_status"] == "RETRYING"

    # Simulate backoff elapsed and witness back online
    db = AuthSession()
    item = db.query(WitnessDeliveryQueue).first()
    item.next_retry_at = utc_now() - timedelta(seconds=10)
    db.commit()

    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, p: _auth_wit_post(wit_client, p),
    )

    res = process_pending_queue(db, force_all=False)
    assert res["attempted"] == 1
    assert res["witnessed"] == 1
    db.refresh(item)
    assert item.delivery_status == "WITNESSED"
    assert item.witnessed_at is not None
    db.close()


def test_duplicate_retry_idempotency(isolated_queue_env, monkeypatch):
    auth_client, AuthSession, wit_client, WitSession, _, _ = isolated_queue_env
    off_hdrs = create_user_and_login(auth_client, AuthSession, "q.off3", "Ministry of Finance", ROLE_ISSUING_OFFICER)
    aud_hdrs = create_user_and_login(auth_client, AuthSession, "q.aud3", "Ministry of Finance", ROLE_AUDITOR)
    _seed_record(auth_client, 1, off_hdrs)

    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, p: _auth_wit_post(wit_client, p),
    )
    assert auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs).json()["witness_accepted"] is True

    # Manual retry pass should not create duplicate witness entries
    retry_res = auth_client.post("/api/v1/checkpoints/retry", headers=aud_hdrs).json()
    assert retry_res["attempted"] == 0
    assert retry_res["pending_remaining"] == 0

    wdb = WitSession()
    assert wdb.query(WitnessedCheckpoint).count() == 1
    wdb.close()


def test_invalid_signature_rejected_before_delivery(isolated_queue_env):
    auth_client, AuthSession, _, _, _, _ = isolated_queue_env
    off_hdrs = create_user_and_login(auth_client, AuthSession, "q.off4", "Ministry of Finance", ROLE_ISSUING_OFFICER)
    h1 = _seed_record(auth_client, 1, off_hdrs)

    db = AuthSession()
    cp = issue_signed_checkpoint(db)
    item = enqueue_checkpoint(db, cp, [h1])
    item.signature_hex = "00" * 64
    db.commit()

    called = {"count": 0}

    def should_not_send(_u, _p):
        called["count"] += 1
        raise AssertionError("Should not send invalid signature to witness")

    res = process_pending_queue(db, force_all=True, post_fn=should_not_send)
    assert res["attempted"] == 1
    assert res["witnessed"] == 0
    assert called["count"] == 0
    db.refresh(item)
    assert item.delivery_status == "FAILED"
    assert "Local signature verification failed" in (item.last_error or "")
    db.close()


def test_multiple_pending_checkpoints_delivered_in_order(isolated_queue_env, monkeypatch):
    auth_client, AuthSession, wit_client, _, _, _ = isolated_queue_env
    off_hdrs = create_user_and_login(auth_client, AuthSession, "q.off5", "Ministry of Finance", ROLE_ISSUING_OFFICER)
    aud_hdrs = create_user_and_login(auth_client, AuthSession, "q.aud5", "Ministry of Finance", ROLE_AUDITOR)

    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, _p: (_ for _ in ()).throw(httpx.ConnectError("Witness offline")),
    )

    for i in range(1, 4):
        _seed_record(auth_client, i, off_hdrs)
        res = auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs).json()
        expected = "RETRYING" if i == 1 else "PENDING"
        assert res["delivery_status"] == expected

    delivered_seqs = []

    def ordered_post(_u, payload):
        delivered_seqs.append(payload["checkpoint_seq"])
        return _auth_wit_post(wit_client, payload)

    monkeypatch.setattr(rq_module, "default_post_to_witness", ordered_post)

    retry_res = auth_client.post("/api/v1/checkpoints/retry", headers=aud_hdrs).json()
    assert retry_res["attempted"] == 3
    assert retry_res["witnessed"] == 3
    assert retry_res["pending_remaining"] == 0
    assert delivered_seqs == [1, 2, 3]


def test_application_restart_preserves_pending_queue(isolated_queue_env, monkeypatch):
    auth_client, AuthSession, wit_client, _, auth_db_path, auth_engine = isolated_queue_env
    off_hdrs = create_user_and_login(auth_client, AuthSession, "q.off6", "Ministry of Finance", ROLE_ISSUING_OFFICER)
    aud_hdrs = create_user_and_login(auth_client, AuthSession, "q.aud6", "Ministry of Finance", ROLE_AUDITOR)
    _seed_record(auth_client, 1, off_hdrs)

    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, _p: (_ for _ in ()).throw(httpx.ConnectError("Witness offline")),
    )
    assert auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs).json()["delivery_status"] == "RETRYING"

    # Simulate authority restart on same SQLite file
    auth_engine.dispose()
    restarted_engine = create_engine(
        f"sqlite:///{auth_db_path}", connect_args={"check_same_thread": False}
    )
    RestartedSession = sessionmaker(autocommit=False, autoflush=False, bind=restarted_engine)

    def override_restarted():
        db_s = RestartedSession()
        try:
            yield db_s
        finally:
            db_s.close()

    authority_app.dependency_overrides[get_db] = override_restarted
    monkeypatch.setattr(
        rq_module,
        "default_post_to_witness",
        lambda _u, p: _auth_wit_post(wit_client, p),
    )

    with TestClient(authority_app) as restarted_client:
        q_before = restarted_client.get("/api/v1/checkpoints/queue").json()
        assert len(q_before) == 1
        assert q_before[0]["delivery_status"] == "RETRYING"

        retry_res = restarted_client.post("/api/v1/checkpoints/retry", headers=aud_hdrs).json()
        assert retry_res["witnessed"] == 1
        assert retry_res["pending_remaining"] == 0
    restarted_engine.dispose()
