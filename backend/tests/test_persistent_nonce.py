import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.services.service_auth import (
    cleanup_expired_nonces,
    compute_hmac_headers,
    verify_hmac_headers_persistent,
)
from witness.app import DEV_FALLBACK_SECRET, app as witness_app, get_witness_db
from witness.models import WitnessBase, WitnessUsedNonce


@pytest.fixture()
def isolated_witness():
    fd, wit_db_path = tempfile.mkstemp(suffix="_nonce_wit.db")
    os.close(fd)

    wit_engine = create_engine(
        f"sqlite:///{wit_db_path}", connect_args={"check_same_thread": False}
    )
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_engine)
    WitnessBase.metadata.create_all(bind=wit_engine)

    def _wit_gen():
        db = WitSession()
        try:
            yield db
        finally:
            db.close()

    witness_app.dependency_overrides[get_witness_db] = _wit_gen
    with TestClient(witness_app) as client:
        yield client, WitSession, wit_engine, wit_db_path

    witness_app.dependency_overrides.clear()
    wit_engine.dispose()
    if os.path.exists(wit_db_path):
        os.remove(wit_db_path)


def test_first_use_acceptance_and_duplicate_rejection(isolated_witness):
    client, WitSession, _, _ = isolated_witness
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")

    # First use accepted
    r1 = client.get("/witness/status", headers=hdrs)
    assert r1.status_code == 200

    # Nonce persisted in DB
    db = WitSession()
    assert db.query(WitnessUsedNonce).filter_by(nonce=hdrs["X-BTL-Nonce"]).count() == 1
    db.close()

    # Duplicate replay rejected
    r2 = client.get("/witness/status", headers=hdrs)
    assert r2.status_code == 401
    assert "replay" in r2.json()["detail"].lower()


def test_concurrent_duplicate_requests_only_one_succeeds(isolated_witness):
    _, WitSession, _, _ = isolated_witness
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")

    def _attempt():
        db = WitSession()
        try:
            ok, code, _ = verify_hmac_headers_persistent(
                db=db,
                nonce_model=WitnessUsedNonce,
                secret=DEV_FALLBACK_SECRET,
                method="GET",
                path="/witness/status",
                body_bytes=b"",
                timestamp_hdr=hdrs["X-BTL-Timestamp"],
                nonce_hdr=hdrs["X-BTL-Nonce"],
                signature_hdr=hdrs["X-BTL-Signature"],
            )
            return ok, code
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: _attempt(), range(4)))

    successes = [r for r in results if r[0] is True]
    rejections = [r for r in results if r[0] is False]
    assert len(successes) == 1
    assert len(rejections) == 3


def test_restart_persistence_rejects_prior_nonce(isolated_witness):
    client, _, wit_engine, wit_db_path = isolated_witness
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")

    assert client.get("/witness/status", headers=hdrs).status_code == 200

    # Simulate Witness service restart on same SQLite DB file
    wit_engine.dispose()
    restarted_engine = create_engine(
        f"sqlite:///{wit_db_path}", connect_args={"check_same_thread": False}
    )
    RestartedSession = sessionmaker(autocommit=False, autoflush=False, bind=restarted_engine)

    def _restarted_gen():
        db = RestartedSession()
        try:
            yield db
        finally:
            db.close()

    witness_app.dependency_overrides[get_witness_db] = _restarted_gen
    with TestClient(witness_app) as restarted_client:
        replay = restarted_client.get("/witness/status", headers=hdrs)
        assert replay.status_code == 401
        assert "replay" in replay.json()["detail"].lower()
    restarted_engine.dispose()


def test_expired_nonce_cleanup(isolated_witness):
    _, WitSession, _, _ = isolated_witness
    db = WitSession()
    now = datetime.now(timezone.utc)
    db.add(WitnessUsedNonce(nonce="expired-nonce-1", expires_at=now - timedelta(seconds=60)))
    db.add(WitnessUsedNonce(nonce="active-nonce-1", expires_at=now + timedelta(seconds=300)))
    db.commit()

    removed = cleanup_expired_nonces(db, WitnessUsedNonce, now=now)
    assert removed == 1
    assert db.query(WitnessUsedNonce).filter_by(nonce="expired-nonce-1").count() == 0
    assert db.query(WitnessUsedNonce).filter_by(nonce="active-nonce-1").count() == 1
    db.close()


def test_invalid_timestamps_and_malformed_headers_rejected(isolated_witness):
    client, _, _, _ = isolated_witness

    # Missing headers
    assert client.get("/witness/status").status_code == 401

    # Non-integer timestamp
    bad_ts = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")
    bad_ts["X-BTL-Timestamp"] = "not-a-timestamp"
    assert client.get("/witness/status", headers=bad_ts).status_code == 401

    # Expired timestamp (>300s skew)
    old_ts = compute_hmac_headers(
        DEV_FALLBACK_SECRET, "GET", "/witness/status", b"", timestamp=int(time.time()) - 600
    )
    assert client.get("/witness/status", headers=old_ts).status_code == 401

    # Wrong signature
    bad_sig = compute_hmac_headers("wrong-secret", "GET", "/witness/status", b"")
    assert client.get("/witness/status", headers=bad_sig).status_code == 401


def test_database_error_fails_closed(isolated_witness, monkeypatch):
    _, WitSession, _, _ = isolated_witness
    hdrs = compute_hmac_headers(DEV_FALLBACK_SECRET, "GET", "/witness/status", b"")
    db = WitSession()

    def _boom():
        raise OperationalError("SELECT 1", {}, Exception("Simulated DB failure"))

    monkeypatch.setattr(db, "commit", _boom)

    ok, code, msg = verify_hmac_headers_persistent(
        db=db,
        nonce_model=WitnessUsedNonce,
        secret=DEV_FALLBACK_SECRET,
        method="GET",
        path="/witness/status",
        body_bytes=b"",
        timestamp_hdr=hdrs["X-BTL-Timestamp"],
        nonce_hdr=hdrs["X-BTL-Nonce"],
        signature_hdr=hdrs["X-BTL-Signature"],
    )
    assert ok is False
    assert code == 503
    assert "fail-closed" in msg.lower()
    db.close()
