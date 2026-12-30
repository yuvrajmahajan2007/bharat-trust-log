import json
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
import app.main as main_module
from app.main import app as authority_app
from app.models.record import GovernmentRecord
from app.services.checkpoint import canonical_checkpoint_payload, issue_signed_checkpoint
from app.services.crypto import sha256_hex, sign_digest_hex
from app.services.auth import ROLE_ISSUING_OFFICER
from app.services.service_auth import compute_hmac_headers
from tests.auth_helpers import create_user_and_login
from witness.app import DEV_FALLBACK_SECRET, app as witness_app, get_witness_db
from witness.models import WitnessBase


def _signed_wit_post(wit_client: TestClient, payload: dict):
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "POST", "/witness/checkpoints", body)
    hdrs["Content-Type"] = "application/json"
    return wit_client.post("/witness/checkpoints", content=body, headers=hdrs)


def _signed_wit_status(wit_client: TestClient):
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")
    return wit_client.get("/witness/status", headers=hdrs)


@pytest.fixture()
def dual_isolated_env(monkeypatch):
    """Create isolated authority and witness SQLite databases + TestClients."""
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()
    fd_auth, auth_db_path = tempfile.mkstemp(suffix="_auth.db")
    fd_wit, wit_db_path = tempfile.mkstemp(suffix="_witness.db")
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
        hdrs = create_user_and_login(
            auth_client, AuthSession, "wit.cp.officer", "Ministry of Finance", ROLE_ISSUING_OFFICER
        )
        auth_client.headers.update(hdrs)
        yield auth_client, AuthSession, wit_client, wit_db_path, wit_engine

    authority_app.dependency_overrides.clear()
    witness_app.dependency_overrides.clear()
    auth_engine.dispose()
    wit_engine.dispose()
    for p in (auth_db_path, wit_db_path):
        if os.path.exists(p):
            os.remove(p)


def _create_records(auth_client: TestClient, count: int):
    hashes = []
    for i in range(count):
        r = auth_client.post(
            "/api/v1/records",
            json={
                "title": f"Phase 3 Record #{i + 1}",
                "department": "Ministry of Finance",
                "category": "Sanction Order",
                "issued_by": "Controller of Accounts",
                "summary": f"Synthetic sanction order #{i + 1}.",
            },
        )
        assert r.status_code == 201
        hashes.append(r.json()["document_hash"])
    return hashes


def _build_signed_payload(cp, leaf_hashes=None):
    return {
        "log_id": cp.log_id,
        "checkpoint_seq": cp.checkpoint_seq,
        "tree_size": cp.tree_size,
        "merkle_root": cp.merkle_root,
        "timestamp": cp.timestamp,
        "checkpoint_hash": cp.checkpoint_hash,
        "signature_hex": cp.signature_hex,
        "public_key_hex": cp.public_key_hex,
        "leaf_hashes": leaf_hashes,
    }


def test_normal_checkpoint_acceptance(dual_isolated_env):
    auth_client, AuthSession, wit_client, _, _ = dual_isolated_env
    hashes = _create_records(auth_client, 3)

    db = AuthSession()
    cp = issue_signed_checkpoint(db)
    db.close()

    resp = _signed_wit_post(wit_client, _build_signed_payload(cp, hashes))
    assert resp.status_code == 201
    data = resp.json()
    assert data["checkpoint_seq"] == 1
    assert data["tree_size"] == 3
    assert data["consistency_mode"] == "PREFIX_ROOT_VERIFIED"


def test_invalid_signature_rejection(dual_isolated_env):
    auth_client, AuthSession, wit_client, _, _ = dual_isolated_env
    hashes = _create_records(auth_client, 2)

    db = AuthSession()
    cp = issue_signed_checkpoint(db)
    db.close()

    bad_payload = _build_signed_payload(cp, hashes)
    bad_payload["signature_hex"] = "00" * 64

    resp = _signed_wit_post(wit_client, bad_payload)
    assert resp.status_code == 400

    status_data = _signed_wit_status(wit_client).json()
    assert any(a["alert_type"] == "INVALID_CHECKPOINT_SIGNATURE" for a in status_data["alerts"])


def test_lower_tree_size_rejection(dual_isolated_env):
    auth_client, AuthSession, wit_client, _, _ = dual_isolated_env
    hashes = _create_records(auth_client, 3)

    db = AuthSession()
    cp1 = issue_signed_checkpoint(db)
    db.close()
    assert _signed_wit_post(wit_client, _build_signed_payload(cp1, hashes)).status_code == 201

    # Craft a validly signed checkpoint with seq=2 but lower tree_size=1
    ts = "2026-12-17T16:00:00+00:00"
    smaller_root = sha256_hex("smaller")
    cp_hash = sha256_hex(canonical_checkpoint_payload(cp1.log_id, 2, 1, smaller_root, ts))
    sig_hex, pub_hex = sign_digest_hex(cp_hash)

    resp = _signed_wit_post(
        wit_client,
        {
            "log_id": cp1.log_id,
            "checkpoint_seq": 2,
            "tree_size": 1,
            "merkle_root": smaller_root,
            "timestamp": ts,
            "checkpoint_hash": cp_hash,
            "signature_hex": sig_hex,
            "public_key_hex": pub_hex,
        },
    )
    assert resp.status_code == 409
    status_data = _signed_wit_status(wit_client).json()
    assert any(a["alert_type"] == "ROLLBACK_LOWER_TREE_SIZE" for a in status_data["alerts"])


def test_conflicting_root_rejection(dual_isolated_env):
    auth_client, AuthSession, wit_client, _, _ = dual_isolated_env
    hashes = _create_records(auth_client, 2)

    db = AuthSession()
    cp1 = issue_signed_checkpoint(db)
    db.close()
    assert _signed_wit_post(wit_client, _build_signed_payload(cp1, hashes)).status_code == 201

    # Craft a validly signed checkpoint with seq=2, same tree_size=2, but conflicting root
    ts = "2026-12-17T16:05:00+00:00"
    fork_root = "a" * 64
    cp_hash = sha256_hex(canonical_checkpoint_payload(cp1.log_id, 2, 2, fork_root, ts))
    sig_hex, pub_hex = sign_digest_hex(cp_hash)

    resp = _signed_wit_post(
        wit_client,
        {
            "log_id": cp1.log_id,
            "checkpoint_seq": 2,
            "tree_size": 2,
            "merkle_root": fork_root,
            "timestamp": ts,
            "checkpoint_hash": cp_hash,
            "signature_hex": sig_hex,
            "public_key_hex": pub_hex,
        },
    )
    assert resp.status_code == 409
    status_data = _signed_wit_status(wit_client).json()
    assert any(a["alert_type"] == "CONFLICTING_MERKLE_ROOT" for a in status_data["alerts"])


def test_authority_rollback_detection_after_tail_truncation(dual_isolated_env, monkeypatch):
    auth_client, AuthSession, wit_client, _, _ = dual_isolated_env
    hashes = _create_records(auth_client, 4)

    db = AuthSession()
    cp1 = issue_signed_checkpoint(db)
    db.close()
    assert _signed_wit_post(wit_client, _build_signed_payload(cp1, hashes)).status_code == 201

    # Wire authority audit route to query our isolated witness TestClient
    import app.api.routes.audit as audit_module

    monkeypatch.setattr(
        audit_module,
        "_fetch_witness_status",
        lambda *_a, **_kw: _signed_wit_status(wit_client).json(),
    )

    # Before truncation: HEALTHY
    healthy = auth_client.get("/api/v1/audit/summary").json()
    assert healthy["integrity_status"] == "HEALTHY"
    assert healthy["latest_witnessed_checkpoint"]["tree_size"] == 4

    # Simulate tail truncation: delete latest 2 records (log_index 2 and 3) from authority DB
    db = AuthSession()
    for idx in (3, 2):
        rec = db.query(GovernmentRecord).filter(GovernmentRecord.log_index == idx).first()
        db.delete(rec)
    db.commit()
    db.close()

    # Authority internal chain looks valid for indices 0..1, but witness catches rollback!
    rolled_back = auth_client.get("/api/v1/audit/summary").json()
    assert rolled_back["integrity_status"] == "COMPROMISED"
    alert_types = {a["alert_type"] for a in rolled_back["integrity_alerts"]}
    assert "ROLLBACK_DETECTED" in alert_types


def test_witness_database_persistence_across_restarts(dual_isolated_env):
    auth_client, AuthSession, wit_client, wit_db_path, wit_engine = dual_isolated_env
    hashes = _create_records(auth_client, 3)

    db = AuthSession()
    cp1 = issue_signed_checkpoint(db)
    db.close()
    assert _signed_wit_post(wit_client, _build_signed_payload(cp1, hashes)).status_code == 201

    # Simulate witness restart by disposing old engine and creating a fresh engine/session on same DB file
    wit_engine.dispose()
    restarted_engine = create_engine(
        f"sqlite:///{wit_db_path}", connect_args={"check_same_thread": False}
    )
    RestartedSession = sessionmaker(autocommit=False, autoflush=False, bind=restarted_engine)

    def override_restarted():
        db_s = RestartedSession()
        try:
            yield db_s
        finally:
            db_s.close()

    witness_app.dependency_overrides[get_witness_db] = override_restarted
    with TestClient(witness_app) as restarted_client:
        latest = restarted_client.get("/witness/latest")
        assert latest.status_code == 200
        assert latest.json()["tree_size"] == 3
        assert latest.json()["checkpoint_seq"] == 1
    restarted_engine.dispose()
