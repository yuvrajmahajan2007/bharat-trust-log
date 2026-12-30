from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app as authority_app
from app.models.checkpoint import SignedCheckpoint
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
from tests.auth_helpers import create_user_and_login
from tests.conftest import attach_isolated_witness


def test_sprint3_consistency_inspector_and_certificate_apis(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    db_path = tmp_path / "sprint3.db"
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
            off_hdrs = create_user_and_login(client, SessionLocal, "s3.off", "Revenue", ROLE_ISSUING_OFFICER)
            aud_hdrs = create_user_and_login(client, SessionLocal, "s3.aud", "Revenue", ROLE_AUDITOR)

            rec_nums = []
            for i in range(5):
                r = client.post(
                    "/api/v1/records",
                    headers=off_hdrs,
                    json={
                        "title": f"Sprint 3 Synthetic Record #{i+1}",
                        "department": "Revenue",
                        "category": "Land Record",
                        "issued_by": "Synthetic Officer",
                        "recipient_name": f"Hidden Citizen #{i+1}",
                        "summary": f"Synthetic record #{i+1} for Sprint 3 consistency & cert.",
                    },
                )
                assert r.status_code == 201
                rec_nums.append(r.json()["record_number"])
                if i in (0, 1, 4):
                    assert client.post("/api/v1/checkpoints/sync", headers=aud_hdrs).status_code == 200

            # 1. GET /api/v1/checkpoints lists checkpoints in ascending order
            cps = client.get("/api/v1/checkpoints").json()
            assert [c["checkpoint_seq"] for c in cps] == [1, 2, 3]
            assert [c["tree_size"] for c in cps] == [1, 2, 5]

            # 2. Valid 1 -> 2 and multi-step 1 -> 5 consistency proofs
            c12 = client.get("/api/v1/audit/consistency?first_size=1&second_size=2").json()
            assert c12["verified"] is True and c12["status"] == "VALID"
            assert c12["first_checkpoint"]["signature_valid"] is True

            c15 = client.get("/api/v1/audit/consistency?first_size=1&second_size=5").json()
            assert c15["verified"] is True and c15["status"] == "VALID"
            assert len(c15["subproof_steps"]) == len(c15["proof"])

            # 3. POST /api/v1/audit/consistency/verify failure modes
            valid_req = {
                "first_size": 1,
                "second_size": 5,
                "first_root": c15["first_root"],
                "second_root": c15["second_root"],
                "proof": c15["proof"],
                "log_id": c15["log_id"],
                "expected_log_id": c15["log_id"],
                "first_checkpoint_seq": 1,
                "second_checkpoint_seq": 3,
            }
            assert client.post("/api/v1/audit/consistency/verify", json=valid_req).json()["status"] == "VALID"

            # Tampered proof
            bad_proof = dict(valid_req, proof=[("0" if c15["proof"][0][0] != "0" else "1") + c15["proof"][0][1:]] + c15["proof"][1:])
            assert client.post("/api/v1/audit/consistency/verify", json=bad_proof).json()["status"] == "INVALID"

            # Incorrect roots
            assert client.post("/api/v1/audit/consistency/verify", json=dict(valid_req, first_root="a" * 64)).json()["status"] == "INVALID"
            assert client.post("/api/v1/audit/consistency/verify", json=dict(valid_req, second_root="b" * 64)).json()["status"] == "INVALID"

            # Wrong log_id
            assert client.post("/api/v1/audit/consistency/verify", json=dict(valid_req, log_id="wrong-log")).json()["status"] == "INVALID"

            # Invalid sizes
            assert client.post("/api/v1/audit/consistency/verify", json=dict(valid_req, first_size=6, second_size=5)).json()["status"] == "INVALID"

            # Missing proof data
            assert client.post("/api/v1/audit/consistency/verify", json=dict(valid_req, proof=[])).json()["status"] == "INCOMPLETE"

            # Corrupted checkpoint signature in DB -> INVALID
            with SessionLocal() as db:
                cp1 = db.query(SignedCheckpoint).filter_by(checkpoint_seq=1).first()
                cp1.signature_hex = "0" * 128
                db.commit()
            assert client.post("/api/v1/audit/consistency/verify", json=valid_req).json()["status"] == "INVALID"

            # 4. QR + Redacted verification data for Printable Certificate
            qr = client.get(f"/api/v1/records/{rec_nums[0]}/qr?format=json").json()
            assert f"record={rec_nums[0]}" in qr["verification_url"]
            assert "Hidden Citizen" not in qr["verification_url"]
            ver = client.post("/api/v1/verify", json={"record_number": rec_nums[0]}).json()
            assert ver["verified"] is True
            assert ver["record"]["recipient_name"] is None
            assert ver["record"]["recipient_redacted"] is True
    finally:
        authority_app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()
