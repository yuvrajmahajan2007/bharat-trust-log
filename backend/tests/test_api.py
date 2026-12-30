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
from pathlib import Path
from tests.auth_helpers import create_user_and_login
from tests.conftest import attach_isolated_witness


@pytest.fixture()
def client_and_session(tmp_path: Path, monkeypatch):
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
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client, TestingSessionLocal
    app.dependency_overrides.clear()
    cleanup_witness()
    test_engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


def test_health_endpoint(client_and_session):
    client, _ = client_and_session
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"


def test_record_lifecycle_amendment_merkle_and_qr(client_and_session):
    client, TestSession = client_and_session
    hdrs = create_user_and_login(
        client, TestSession, "api.officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
    )

    r1 = client.post(
        "/api/v1/records",
        headers=hdrs,
        json={
            "title": "Municipal Domicile Certificate (Demo)",
            "department": "State Revenue & Land Records",
            "category": "Certificate",
            "issued_by": "SDM Office",
            "recipient_name": "Aarav Sharma (Synthetic Demo)",
            "summary": "Initial domicile certificate issuance.",
            "metadata": {"district": "Jaipur-Demo"},
        },
    )
    assert r1.status_code == 201
    rec1 = r1.json()
    assert rec1["log_index"] == 0
    assert rec1["record_action"] == "ISSUED"
    assert rec1["version"] == 1

    r2 = client.post(
        "/api/v1/records",
        headers=hdrs,
        json={
            "title": "Amended Domicile Certificate — Address Correction",
            "department": "State Revenue & Land Records",
            "category": "Certificate",
            "issued_by": "SDM Office",
            "recipient_name": "Aarav Sharma (Synthetic Demo)",
            "summary": "Linked amendment correcting ward number; original remains immutable.",
            "metadata": {"district": "Jaipur-Demo", "ward": "14"},
            "record_action": "AMENDED",
            "parent_record_number": rec1["record_number"],
        },
    )
    assert r2.status_code == 201
    rec2 = r2.json()
    assert rec2["log_index"] == 1
    assert rec2["record_action"] == "AMENDED"
    assert rec2["version"] == 2
    assert rec2["parent_record_number"] == rec1["record_number"]
    assert rec2["previous_hash"] == rec1["document_hash"]

    # Verify original record: cryptographically valid, but notes superseded_by rec2
    v1 = client.post("/api/v1/verify", json={"record_number": rec1["record_number"]})
    assert v1.status_code == 200
    v1_data = v1.json()
    assert v1_data["verified"] is True
    assert v1_data["superseded_by"] == rec2["record_number"]
    assert v1_data["latest_version_action"] == "AMENDED"
    assert v1_data["signature_valid"] is True
    assert v1_data["merkle_inclusion_valid"] is True
    assert v1_data["chain_link_valid"] is True
    assert "does NOT independently verify the factual truth" in v1_data["integrity_disclaimer"]

    # QR endpoints
    qr_png = client.get(f"/api/v1/records/{rec1['record_number']}/qr")
    assert qr_png.status_code == 200
    assert qr_png.headers["content-type"] == "image/png"

    qr_json = client.get(f"/api/v1/records/{rec1['record_number']}/qr?format=json")
    assert qr_json.status_code == 200
    assert qr_json.json()["qr_data_uri"].startswith("data:image/png;base64,")


def test_tampering_and_deletion_detection(client_and_session):
    client, SessionLocal = client_and_session
    hdrs = create_user_and_login(
        client, SessionLocal, "api.tamper.officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
    )

    for i in range(3):
        resp = client.post(
            "/api/v1/records",
            headers=hdrs,
            json={
                "title": f"Synthetic Land Record #{i + 1}",
                "department": "State Revenue & Land Records",
                "category": "Land Record",
                "issued_by": "Tehsildar",
                "summary": f"Original summary for plot {i + 1}.",
            },
        )
        assert resp.status_code == 201

    healthy_audit = client.get("/api/v1/audit/summary").json()
    assert healthy_audit["integrity_status"] == "HEALTHY"
    assert healthy_audit["integrity_alerts"] == []

    # Simulate direct DB tampering on record 0
    db = SessionLocal()
    rec0 = db.query(GovernmentRecord).filter(GovernmentRecord.log_index == 0).first()
    rec0_number = rec0.record_number
    rec0.summary = "SILENTLY TAMPERED SUMMARY"
    db.commit()
    db.close()

    tampered_audit = client.get("/api/v1/audit/summary").json()
    assert tampered_audit["integrity_status"] == "COMPROMISED"
    alert_types = {a["alert_type"] for a in tampered_audit["integrity_alerts"]}
    assert "HASH_TAMPERING_DETECTED" in alert_types

    verify_tampered = client.post("/api/v1/verify", json={"record_number": rec0_number}).json()
    assert verify_tampered["verified"] is False
    assert verify_tampered["signature_valid"] is False

    # Simulate deletion of middle record (log_index == 1)
    db = SessionLocal()
    rec1 = db.query(GovernmentRecord).filter(GovernmentRecord.log_index == 1).first()
    db.delete(rec1)
    db.commit()
    db.close()

    deleted_audit = client.get("/api/v1/audit/summary").json()
    assert deleted_audit["integrity_status"] == "COMPROMISED"
    alert_types = {a["alert_type"] for a in deleted_audit["integrity_alerts"]}
    assert "SEQUENCE_GAP_OR_REORDER" in alert_types
    assert "CHAIN_LINK_MISMATCH" in alert_types
