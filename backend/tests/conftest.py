import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from witness.app import app as witness_app, get_witness_db
from witness.crypto import get_witness_public_key_hex
from witness.models import WitnessBase


@pytest.fixture(autouse=True)
def _isolate_tests_from_live_local_witness(monkeypatch):
    """
    Prevent isolated pytest suites from accidentally talking to a live local
    Witness process running on 127.0.0.1:8001.
    """
    monkeypatch.setenv("WITNESS_BASE_URL", "http://127.0.0.1:59999")
    from app.core.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def attach_isolated_witness(tmp_path: Path, monkeypatch):
    """
    Create an isolated in-process Witness DB + TestClient and wire Authority
    status/checkpoint calls to it for end-to-end verification tests.
    Returns a cleanup callable.
    """
    wit_db = tmp_path / "isolated_witness.db"
    wit_engine = create_engine(f"sqlite:///{wit_db}", connect_args={"check_same_thread": False})
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_engine)
    WitnessBase.metadata.create_all(bind=wit_engine)

    def override_wit():
        db = WitSession()
        try:
            yield db
        finally:
            db.close()

    witness_app.dependency_overrides[get_witness_db] = override_wit
    wit_client = TestClient(witness_app)

    monkeypatch.setenv("WITNESS_PUBLIC_KEY_HEX", get_witness_public_key_hex())
    from app.core.config import get_settings
    from app.services.service_auth import compute_hmac_headers

    get_settings.cache_clear()

    import app.api.routes.audit as audit_mod
    import app.api.routes.verify as verify_mod
    import app.services.retry_queue as rq_mod

    def _fetch_status(_url: str, log_id=None):
        settings = get_settings()
        hdrs = compute_hmac_headers(
            secret=settings.get_witness_shared_secret(),
            method="GET",
            path="/witness/status",
            body_bytes=b"",
        )
        params = {"log_id": log_id} if log_id else None
        r = wit_client.get("/witness/status", headers=hdrs, params=params)
        return r.json() if r.status_code == 200 else None

    def _post_cp(_url: str, payload: dict):
        settings = get_settings()
        body_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        hdrs = compute_hmac_headers(
            secret=settings.get_witness_shared_secret(),
            method="POST",
            path="/witness/checkpoints",
            body_bytes=body_bytes,
        )
        hdrs["Content-Type"] = "application/json"
        return wit_client.post("/witness/checkpoints", content=body_bytes, headers=hdrs)

    monkeypatch.setattr(audit_mod, "_fetch_witness_status", _fetch_status)
    monkeypatch.setattr(verify_mod, "_fetch_witness_status", _fetch_status)
    monkeypatch.setattr(rq_mod, "default_post_to_witness", _post_cp)

    def cleanup():
        witness_app.dependency_overrides.clear()
        wit_engine.dispose()

    return cleanup
