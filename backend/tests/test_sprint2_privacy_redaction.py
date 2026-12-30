from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app as authority_app
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
from tests.auth_helpers import create_user_and_login
from tests.conftest import attach_isolated_witness


def test_sprint2_public_redaction_and_authorized_department_access(tmp_path: Path, monkeypatch):
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    db_path = tmp_path / "sprint2_privacy.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    authority_app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(authority_app) as client:
            rev_hdrs = create_user_and_login(client, SessionLocal, "s2.rev", "Revenue", ROLE_ISSUING_OFFICER)
            aud_hdrs = create_user_and_login(client, SessionLocal, "s2.aud", "Revenue", ROLE_AUDITOR)
            other_hdrs = create_user_and_login(client, SessionLocal, "s2.trn", "Transport", ROLE_ISSUING_OFFICER)

            created = client.post(
                "/api/v1/records",
                headers=rev_hdrs,
                json={
                    "title": "Synthetic Privacy Test Record",
                    "department": "Revenue",
                    "category": "Certificate",
                    "issued_by": "Synthetic Officer",
                    "recipient_name": "Priya Nair (Synthetic)",
                    "summary": "Synthetic privacy test record.",
                    "metadata": {
                        "district": "Pune-Demo",
                        "aadhaar": "0000-0000-0000",
                        "nested": {"phone": "9999900000", "code": "OK-1"},
                    },
                },
            )
            assert created.status_code == 201
            rec_num = created.json()["record_number"]
            assert created.json()["recipient_name"] == "Priya Nair (Synthetic)"

            # 1. Public list & detail redact recipient_name and sensitive metadata
            pub_list = client.get("/api/v1/records")
            assert pub_list.status_code == 200
            assert "Priya Nair" not in pub_list.text
            assert "0000-0000-0000" not in pub_list.text
            assert "9999900000" not in pub_list.text
            item = pub_list.json()[0]
            assert item["recipient_name"] is None
            assert item["recipient_redacted"] is True
            assert item["metadata"]["district"] == "Pune-Demo"
            assert item["metadata"]["aadhaar"] == "[REDACTED]"
            assert item["metadata"]["nested"]["phone"] == "[REDACTED]"
            assert item["metadata"]["nested"]["code"] == "OK-1"

            pub_detail = client.get(f"/api/v1/records/{rec_num}")
            assert pub_detail.status_code == 200
            assert pub_detail.json()["recipient_name"] is None
            assert "Priya Nair" not in pub_detail.text

            # 2. Public verification still passes with redacted record
            ver = client.post("/api/v1/verify", json={"record_number": rec_num})
            assert ver.status_code == 200
            ver_data = ver.json()
            assert ver_data["verified"] is True
            assert ver_data["merkle_inclusion_valid"] is True
            assert ver_data["signature_valid"] is True
            assert ver_data["record"]["recipient_name"] is None
            assert ver_data["record"]["recipient_redacted"] is True
            assert "Priya Nair" not in ver.text

            # 3. Authorized same-department officer retains full access
            prot_list = client.get("/api/v1/records/department/protected", headers=rev_hdrs)
            assert prot_list.status_code == 200
            assert prot_list.json()[0]["recipient_name"] == "Priya Nair (Synthetic)"

            prot_one = client.get(f"/api/v1/records/department/protected/{rec_num}", headers=rev_hdrs)
            assert prot_one.status_code == 200
            assert prot_one.json()["recipient_name"] == "Priya Nair (Synthetic)"
            assert prot_one.json()["metadata"]["aadhaar"] == "0000-0000-0000"

            # 4. Unauthenticated, Auditor, and cross-tenant requests denied
            assert client.get(f"/api/v1/records/department/protected/{rec_num}", headers=aud_hdrs).status_code == 403
            r_cross = client.get(f"/api/v1/records/department/protected/{rec_num}", headers=other_hdrs)
            assert r_cross.status_code == 403
            assert "Priya Nair" not in r_cross.text

            client.cookies.clear()
            assert client.get(f"/api/v1/records/department/protected/{rec_num}").status_code == 401

            # 5. Proof bundle requires auth, blocks cross-tenant, and includes commitment_salt + privacy_notice
            assert "commitment_salt" not in pub_detail.text
            assert client.get(f"/api/v1/records/{rec_num}/proof-bundle").status_code == 401
            assert client.get(f"/api/v1/records/{rec_num}/proof-bundle", headers=other_hdrs).status_code == 403
            pb = client.get(f"/api/v1/records/{rec_num}/proof-bundle", headers=rev_hdrs)
            assert pb.status_code == 200
            assert len(pb.json()["canonical_payload"]["commitment_salt"]) == 64
            assert "not anonymization" in pb.json()["privacy_notice"].lower()
    finally:
        authority_app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()
