import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
import app.main as main_module
from app.main import app
from app.models.record import GovernmentRecord
from app.services.auth import ROLE_ISSUING_OFFICER
from tests.auth_helpers import create_user_and_login


@pytest.fixture()
def isolated_env(monkeypatch):
    """Create a completely isolated temporary SQLite database per test."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    test_engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    monkeypatch.setattr(main_module, "engine", test_engine)
    monkeypatch.setattr(main_module, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(main_module, "seed_demo_records_if_empty", lambda _db: 0)
    import app.api.routes.audit as audit_module
    monkeypatch.setattr(audit_module, "_fetch_witness_status", lambda *_a, **_kw: None)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()
    test_engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


def _insert_three_synthetic_records(client: TestClient, SessionLocal=None) -> list[dict]:
    if SessionLocal is not None:
        hdrs = create_user_and_login(
            client, SessionLocal, "tamper.officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
        )
    else:
        hdrs = {}
    records = []
    samples = [
        ("Synthetic Domicile Certificate #1", "State Revenue & Land Records", "Certificate"),
        ("Synthetic Land Khatauni Extract #2", "State Revenue & Land Records", "Land Record"),
        ("Synthetic FSSAI State Licence #3", "State Revenue & Land Records", "Licence"),
    ]
    for idx, (title, dept, cat) in enumerate(samples):
        resp = client.post(
            "/api/v1/records",
            headers=hdrs,
            json={
                "title": title,
                "department": dept,
                "category": cat,
                "issued_by": f"Authorized Officer #{idx + 1} (Demo)",
                "recipient_name": f"Synthetic Beneficiary #{idx + 1}",
                "summary": f"Official synthetic record summary #{idx + 1}.",
                "metadata": {"demo_seq": str(idx + 1)},
            },
        )
        assert resp.status_code == 201
        records.append(resp.json())
    return records


def test_clean_database_reports_healthy(isolated_env):
    client, SessionLocal = isolated_env

    # Empty clean DB
    empty_audit = client.get("/api/v1/audit/summary").json()
    assert empty_audit["total_records"] == 0
    assert empty_audit["integrity_status"] == "HEALTHY"
    assert empty_audit["integrity_alerts"] == []

    # Clean DB with 3 synthetic records
    _insert_three_synthetic_records(client, SessionLocal)
    populated_audit = client.get("/api/v1/audit/summary").json()
    assert populated_audit["total_records"] == 3
    assert populated_audit["integrity_status"] == "HEALTHY"
    assert populated_audit["integrity_alerts"] == []


def test_direct_document_data_tampering_detected(isolated_env):
    client, SessionLocal = isolated_env
    _insert_three_synthetic_records(client, SessionLocal)

    assert client.get("/api/v1/audit/summary").json()["integrity_status"] == "HEALTHY"

    db = SessionLocal()
    target = db.query(GovernmentRecord).filter(GovernmentRecord.log_index == 0).first()
    target_number = target.record_number
    target.summary = "UNAUTHORIZED DIRECT DB EDIT"
    db.commit()
    db.close()

    audit = client.get("/api/v1/audit/summary").json()
    assert audit["integrity_status"] == "COMPROMISED"
    alert_types = {a["alert_type"] for a in audit["integrity_alerts"]}
    assert "HASH_TAMPERING_DETECTED" in alert_types

    verify = client.post("/api/v1/verify", json={"record_number": target_number}).json()
    assert verify["verified"] is False
    assert verify["signature_valid"] is False


def test_middle_record_deletion_detected(isolated_env):
    client, SessionLocal = isolated_env
    _insert_three_synthetic_records(client, SessionLocal)

    db = SessionLocal()
    middle = db.query(GovernmentRecord).filter(GovernmentRecord.log_index == 1).first()
    db.delete(middle)
    db.commit()
    db.close()

    audit = client.get("/api/v1/audit/summary").json()
    assert audit["integrity_status"] == "COMPROMISED"
    alert_types = {a["alert_type"] for a in audit["integrity_alerts"]}
    assert "SEQUENCE_GAP_OR_REORDER" in alert_types
    assert "CHAIN_LINK_MISMATCH" in alert_types


def test_previous_hash_modification_detected(isolated_env):
    client, SessionLocal = isolated_env
    _insert_three_synthetic_records(client, SessionLocal)

    db = SessionLocal()
    rec2 = db.query(GovernmentRecord).filter(GovernmentRecord.log_index == 2).first()
    rec2.previous_hash = "f" * 64
    db.commit()
    db.close()

    audit = client.get("/api/v1/audit/summary").json()
    assert audit["integrity_status"] == "COMPROMISED"
    alert_types = {a["alert_type"] for a in audit["integrity_alerts"]}
    assert "CHAIN_LINK_MISMATCH" in alert_types


def test_invalid_ed25519_signature_detected(isolated_env):
    client, SessionLocal = isolated_env
    _insert_three_synthetic_records(client, SessionLocal)

    db = SessionLocal()
    rec1 = db.query(GovernmentRecord).filter(GovernmentRecord.log_index == 1).first()
    rec1_number = rec1.record_number
    rec1.signature_hex = "00" * 64
    db.commit()
    db.close()

    audit = client.get("/api/v1/audit/summary").json()
    assert audit["integrity_status"] == "COMPROMISED"
    alert_types = {a["alert_type"] for a in audit["integrity_alerts"]}
    assert "INVALID_ED25519_SIGNATURE" in alert_types

    verify = client.post("/api/v1/verify", json={"record_number": rec1_number}).json()
    assert verify["verified"] is False
    assert verify["signature_valid"] is False
