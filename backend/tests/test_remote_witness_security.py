import json
import os
import tempfile
import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.core.database import Base, get_db
import app.main as main_module
from app.main import app as authority_app
from app.services.crypto import get_key_fingerprint, get_public_key_hex
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
import app.services.retry_queue as rq_module
from app.services.service_auth import compute_hmac_headers
from tests.auth_helpers import create_user_and_login
from witness.app import DEV_FALLBACK_SECRET, app as witness_app, get_witness_db
from witness.crypto import get_witness_public_key_hex
from witness.models import WitnessBase


@pytest.fixture()
def remote_sec_env(monkeypatch):
    fd_auth, auth_db_path = tempfile.mkstemp(suffix="_rsec_auth.db")
    fd_wit, wit_db_path = tempfile.mkstemp(suffix="_rsec_wit.db")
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
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()
    import app.api.routes.audit as audit_module
    monkeypatch.setattr(audit_module, "_fetch_witness_status", lambda *_a, **_kw: None)

    authority_app.dependency_overrides[get_db] = lambda: (db := AuthSession())
    witness_app.dependency_overrides[get_witness_db] = lambda: (wdb := WitSession())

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
        yield auth_client, AuthSession, wit_client

    authority_app.dependency_overrides.clear()
    witness_app.dependency_overrides.clear()
    auth_engine.dispose()
    wit_engine.dispose()
    for p in (auth_db_path, wit_db_path):
        if os.path.exists(p):
            os.remove(p)


def test_independent_authority_and_witness_keypairs():
    auth_pub = get_public_key_hex()
    wit_pub = get_witness_public_key_hex()
    assert auth_pub != wit_pub
    assert get_key_fingerprint(auth_pub) != get_key_fingerprint(wit_pub)


def test_hmac_auth_missing_wrong_expired_and_replayed(remote_sec_env):
    _, _, wit_client = remote_sec_env

    # 1. Missing headers -> 401
    assert wit_client.get("/witness/status").status_code == 401

    # 2. Wrong secret -> 401
    bad_hdrs = compute_hmac_headers("wrong-secret", "GET", "/witness/status", b"")
    assert wit_client.get("/witness/status", headers=bad_hdrs).status_code == 401

    # 3. Expired timestamp -> 401
    expired_hdrs = compute_hmac_headers(
        DEV_FALLBACK_SECRET, "GET", "/witness/status", b"", timestamp=int(time.time()) - 600
    )
    assert wit_client.get("/witness/status", headers=expired_hdrs).status_code == 401

    # 4. Valid request succeeds, replay of exact same nonce -> 401
    ok_hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")
    assert wit_client.get("/witness/status", headers=ok_hdrs).status_code == 200
    assert wit_client.get("/witness/status", headers=ok_hdrs).status_code == 401


def test_invalid_witness_receipt_rejected_by_authority(remote_sec_env, monkeypatch):
    auth_client, AuthSession, wit_client = remote_sec_env
    off_hdrs = create_user_and_login(
        auth_client, AuthSession, "rsec.officer", "Ministry of Finance", ROLE_ISSUING_OFFICER
    )
    aud_hdrs = create_user_and_login(
        auth_client, AuthSession, "rsec.auditor", "Ministry of Finance", ROLE_AUDITOR
    )

    r = auth_client.post(
        "/api/v1/records",
        headers=off_hdrs,
        json={
            "title": "Receipt Verification Test Record",
            "department": "Ministry of Finance",
            "category": "Sanction Order",
            "issued_by": "Controller",
            "summary": "Verify witness receipt signature.",
        },
    )
    assert r.status_code == 201

    # Intercept witness response and tamper with witness_signature_hex
    class _TamperedReceiptResp:
        def __init__(self, real_resp):
            self.status_code = real_resp.status_code
            self._data = real_resp.json()
            self._data["witness_signature_hex"] = "ff" * 64

        def json(self):
            return self._data

    def tampered_post(_url, payload):
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "POST", "/witness/checkpoints", body)
        hdrs["Content-Type"] = "application/json"
        return _TamperedReceiptResp(wit_client.post("/witness/checkpoints", content=body, headers=hdrs))

    monkeypatch.setattr(rq_module, "default_post_to_witness", tampered_post)

    sync_res = auth_client.post("/api/v1/checkpoints/sync", headers=aud_hdrs).json()
    assert sync_res["witness_accepted"] is False
    assert sync_res["delivery_status"] == "FAILED"
    assert "receipt" in sync_res["witness_error"].lower()


def test_untrusted_authority_key_rejected_by_witness(remote_sec_env):
    _, _, wit_client = remote_sec_env

    # Generate a rogue Ed25519 keypair not matching TRUSTED_AUTHORITY_PUBLIC_KEY_HEX
    rogue_priv = ed25519.Ed25519PrivateKey.generate()
    rogue_pub_hex = rogue_priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
    ).hex()

    payload = {
        "log_id": "bharat-trust-log-authority-v1",
        "checkpoint_seq": 1,
        "tree_size": 1,
        "merkle_root": "a" * 64,
        "timestamp": "2026-12-17T16:30:00+00:00",
        "checkpoint_hash": "b" * 64,
        "signature_hex": "c" * 128,
        "public_key_hex": rogue_pub_hex,
    }
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "POST", "/witness/checkpoints", body)
    hdrs["Content-Type"] = "application/json"

    resp = wit_client.post("/witness/checkpoints", content=body, headers=hdrs)
    assert resp.status_code == 403


def test_https_enforced_for_remote_witness_in_production():
    prod_http = Settings(
        APP_ENV="production",
        WITNESS_BASE_URL="http://witness.example.gov.in",
        WITNESS_SHARED_SECRET="super-secret",
    )
    with pytest.raises(ValueError, match="must use HTTPS"):
        prod_http.get_witness_base_url()

    prod_https = Settings(
        APP_ENV="production",
        WITNESS_BASE_URL="https://witness.example.gov.in",
        WITNESS_SHARED_SECRET="super-secret",
    )
    assert prod_https.get_witness_base_url() == "https://witness.example.gov.in"
