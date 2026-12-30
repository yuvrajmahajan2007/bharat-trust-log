import json
import shutil
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import DEV_FALLBACK_WITNESS_SECRET
from app.core.database import Base, get_db
from app.main import app as authority_app
from app.models.record import GovernmentRecord
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
from app.services.service_auth import compute_hmac_headers
from tests.auth_helpers import create_user_and_login
from witness.app import app as witness_app, get_witness_db
from witness.crypto import get_witness_public_key_hex, verify_witness_receipt
from witness.models import WitnessBase, WitnessedCheckpoint


def test_phase25_supervised_synthetic_land_records_pilot_simulation(tmp_path: Path, monkeypatch):
    auth_db_path = tmp_path / "p25_authority.db"
    wit_db_path = tmp_path / "p25_witness.db"

    auth_engine = create_engine(f"sqlite:///{auth_db_path}", connect_args={"check_same_thread": False})
    wit_engine = create_engine(f"sqlite:///{wit_db_path}", connect_args={"check_same_thread": False})
    AuthSession = sessionmaker(autocommit=False, autoflush=False, bind=auth_engine)
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_engine)

    Base.metadata.create_all(bind=auth_engine)
    WitnessBase.metadata.create_all(bind=wit_engine)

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

    import app.api.routes.audit as audit_module
    import app.api.routes.verify as verify_module
    import app.services.retry_queue as rq_module

    try:
        with TestClient(authority_app) as auth_client, TestClient(witness_app) as wit_client:
            def isolated_post(_url: str, payload: dict):
                body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                hdrs = compute_hmac_headers(DEV_FALLBACK_WITNESS_SECRET, "POST", "/witness/checkpoints", body)
                hdrs["Content-Type"] = "application/json"
                return wit_client.post("/witness/checkpoints", content=body, headers=hdrs)

            def isolated_status(_url: str, log_id=None):
                hdrs = compute_hmac_headers(DEV_FALLBACK_WITNESS_SECRET, "GET", "/witness/status", b"")
                params = {"log_id": log_id} if log_id else None
                r = wit_client.get("/witness/status", headers=hdrs, params=params)
                return r.json() if r.status_code == 200 else None

            monkeypatch.setattr(rq_module, "default_post_to_witness", isolated_post)
            monkeypatch.setattr(audit_module, "_fetch_witness_status", isolated_status)
            monkeypatch.setattr(verify_module, "_fetch_witness_status", isolated_status)

            dept = "Maharashtra Revenue & Land Records (Synthetic)"
            officer_hdrs = create_user_and_login(auth_client, AuthSession, "p25.rev.officer", dept, ROLE_ISSUING_OFFICER)
            auditor_hdrs = create_user_and_login(auth_client, AuthSession, "p25.auditor", dept, ROLE_AUDITOR)
            other_hdrs = create_user_and_login(
                auth_client, AuthSession, "p25.transport.officer", "Transport (Synthetic)", ROLE_ISSUING_OFFICER
            )

            # 1. Role & cross-tenant restrictions
            assert auth_client.post(
                "/api/v1/records",
                headers=auditor_hdrs,
                json={
                    "title": "Unauthorized Auditor Issue",
                    "department": dept,
                    "category": "Land Record Extract",
                    "issued_by": "Auditor",
                    "summary": "Should be denied",
                },
            ).status_code == 403
            assert auth_client.post(
                "/api/v1/records",
                headers=other_hdrs,
                json={
                    "title": "Cross-Tenant Issue",
                    "department": dept,
                    "category": "Land Record Extract",
                    "issued_by": "Transport Officer",
                    "summary": "Should be denied",
                },
            ).status_code == 403

            # 2. Issue synthetic land-record extract (v1)
            r_v1 = auth_client.post(
                "/api/v1/records",
                headers=officer_hdrs,
                json={
                    "title": "Synthetic Land Record Extract — Parcel SYN-901/2",
                    "department": dept,
                    "category": "Land Record Extract",
                    "issued_by": "Synthetic Circle Officer, Taluka Sample-A",
                    "recipient_name": "Synthetic Holder A",
                    "summary": "Synthetic demonstration extract only (non-official).",
                    "metadata": {
                        "synthetic": True,
                        "district_code": "SYN-DIST-01",
                        "taluka_code": "SYN-TAL-A",
                        "survey_number_synthetic": "SYN-901/2",
                    },
                },
            )
            assert r_v1.status_code == 201
            v1_num = r_v1.json()["record_number"]

            # Sync checkpoint 1 (tree_size=1)
            s1 = auth_client.post("/api/v1/checkpoints/sync", headers=auditor_hdrs)
            assert s1.status_code == 200 and s1.json()["witness_accepted"] is True

            # 3. Issue linked amendment (v2)
            r_v2 = auth_client.post(
                "/api/v1/records",
                headers=officer_hdrs,
                json={
                    "title": "Synthetic Land Record Extract — Amended Area SYN-901/2",
                    "department": dept,
                    "category": "Land Record Extract",
                    "issued_by": "Synthetic Circle Officer, Taluka Sample-A",
                    "recipient_name": "Synthetic Holder A",
                    "summary": "Synthetic clerical area correction linked to v1.",
                    "record_action": "AMENDED",
                    "parent_record_number": v1_num,
                    "metadata": {
                        "synthetic": True,
                        "district_code": "SYN-DIST-01",
                        "taluka_code": "SYN-TAL-A",
                        "survey_number_synthetic": "SYN-901/2",
                        "amendment_note": "Synthetic boundary correction",
                    },
                },
            )
            assert r_v2.status_code == 201
            v2_data = r_v2.json()
            assert v2_data["version"] == 2 and v2_data["parent_record_number"] == v1_num

            # 4. Citizen verification of v1 (superseded) & v2 (current)
            ver_v1 = auth_client.post("/api/v1/verify", json={"record_number": v1_num}).json()
            assert ver_v1["verified"] is True
            assert ver_v1["superseded_by"] == v2_data["record_number"]
            assert ver_v1["latest_version_action"] == "AMENDED"
            assert "newer linked version" in ver_v1["reason"].lower()
            assert "factual truth" in ver_v1["integrity_disclaimer"].lower()

            ver_v2 = auth_client.post("/api/v1/verify", json={"record_number": v2_data["record_number"]}).json()
            assert ver_v2["verified"] is True
            assert ver_v2["superseded_by"] is None
            assert ver_v2["merkle_inclusion_valid"] is True

            # 5. Witness checkpoint 2 + RFC 9162 consistency + receipt verification
            s2 = auth_client.post("/api/v1/checkpoints/sync", headers=auditor_hdrs)
            assert s2.status_code == 200
            s2_data = s2.json()
            assert s2_data["witness_accepted"] is True
            wit_cp = s2_data["witness_checkpoint"]
            assert wit_cp["consistency_mode"] in ("PREFIX_ROOT_VERIFIED", "PREFIX_AND_RFC9162_VERIFIED")
            assert verify_witness_receipt(
                log_id=wit_cp["log_id"],
                checkpoint_seq=wit_cp["checkpoint_seq"],
                tree_size=wit_cp["tree_size"],
                merkle_root=wit_cp["merkle_root"],
                checkpoint_hash=wit_cp["checkpoint_hash"],
                accepted_at=wit_cp["accepted_at"],
                receipt_hash=wit_cp["receipt_hash"],
                witness_signature_hex=wit_cp["witness_signature_hex"],
                witness_public_key_hex=get_witness_public_key_hex(),
            )

            rfc_resp = auth_client.get("/api/v1/audit/consistency?first_size=1&second_size=2")
            assert rfc_resp.status_code == 200 and rfc_resp.json()["verified"] is True

            # 6. Isolated backup & restore before tampering test
            backup_dir = tmp_path / "backup"
            backup_dir.mkdir()
            auth_engine.dispose()
            wit_engine.dispose()
            shutil.copy2(auth_db_path, backup_dir / "authority.db")
            shutil.copy2(wit_db_path, backup_dir / "witness.db")

            restored_auth = tmp_path / "restored_authority.db"
            restored_wit = tmp_path / "restored_witness.db"
            shutil.copy2(backup_dir / "authority.db", restored_auth)
            shutil.copy2(backup_dir / "witness.db", restored_wit)

            r_wit_eng = create_engine(f"sqlite:///{restored_wit}", connect_args={"check_same_thread": False})
            with sessionmaker(bind=r_wit_eng)() as rw_db:
                assert rw_db.query(WitnessedCheckpoint).count() == 4  # 2 auto-checkpoints + 2 manual syncs
            r_wit_eng.dispose()

            # 7. Isolated tampering test & detection
            with AuthSession() as db:
                rec = db.query(GovernmentRecord).filter_by(record_number=v1_num).first()
                rec.summary = "TAMPERED_SYNTHETIC_SUMMARY"
                db.commit()

            audit_after = auth_client.get("/api/v1/audit/summary").json()
            assert audit_after["integrity_status"] == "COMPROMISED"
            assert any(a["alert_type"] == "HASH_TAMPERING_DETECTED" for a in audit_after["integrity_alerts"])
    finally:
        authority_app.dependency_overrides.clear()
        witness_app.dependency_overrides.clear()
