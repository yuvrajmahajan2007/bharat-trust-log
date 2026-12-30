import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import DEV_FALLBACK_WITNESS_SECRET
from app.core.database import Base, get_db
from app.main import app as authority_app
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
from app.services.service_auth import compute_hmac_headers
from tests.auth_helpers import create_user_and_login
from witness.app import app as witness_app, get_witness_db
from witness.models import WitnessBase


def test_proof_bundle_export_and_incomplete_before_checkpoint(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    auth_db = tmp_path / "pb_auth.db"
    wit_db = tmp_path / "pb_wit.db"
    auth_eng = create_engine(f"sqlite:///{auth_db}", connect_args={"check_same_thread": False})
    wit_eng = create_engine(f"sqlite:///{wit_db}", connect_args={"check_same_thread": False})
    AuthSession = sessionmaker(autocommit=False, autoflush=False, bind=auth_eng)
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_eng)
    Base.metadata.create_all(bind=auth_eng)
    WitnessBase.metadata.create_all(bind=wit_eng)

    def override_auth():
        db = AuthSession()
        try:
            yield db
        finally:
            db.close()

    def override_wit():
        db = WitSession()
        try:
            yield db
        finally:
            db.close()

    authority_app.dependency_overrides[get_db] = override_auth
    witness_app.dependency_overrides[get_witness_db] = override_wit

    import app.services.retry_queue as rq_module
    import app.api.routes.audit as audit_module

    try:
        with TestClient(authority_app) as client, TestClient(witness_app) as w_client:
            def post_wit(_url: str, payload: dict):
                body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                hdrs = compute_hmac_headers(DEV_FALLBACK_WITNESS_SECRET, "POST", "/witness/checkpoints", body)
                hdrs["Content-Type"] = "application/json"
                return w_client.post("/witness/checkpoints", content=body, headers=hdrs)

            def fetch_wit(_url: str, log_id=None):
                hdrs = compute_hmac_headers(DEV_FALLBACK_WITNESS_SECRET, "GET", "/witness/status", b"")
                params = {"log_id": log_id} if log_id else None
                return w_client.get("/witness/status", headers=hdrs, params=params).json()

            monkeypatch.setattr(rq_module, "default_post_to_witness", post_wit)
            monkeypatch.setattr(audit_module, "_fetch_witness_status", fetch_wit)

            off_hdrs = create_user_and_login(client, AuthSession, "pb.officer", "Revenue", ROLE_ISSUING_OFFICER)
            aud_hdrs = create_user_and_login(client, AuthSession, "pb.auditor", "Revenue", ROLE_AUDITOR)

            rec = client.post(
                "/api/v1/records",
                headers=off_hdrs,
                json={
                    "title": "Proof Bundle Synthetic Record",
                    "department": "Revenue",
                    "category": "Certificate",
                    "issued_by": "Synthetic Officer",
                    "summary": "Testing proof-bundle export.",
                },
            ).json()

            # Auditor role (403) and unauthenticated (401) proof-bundle export must be rejected
            assert client.get(f"/api/v1/records/{rec['record_number']}/proof-bundle", headers=aud_hdrs).status_code == 403
            client.cookies.clear()
            assert client.get(f"/api/v1/records/{rec['record_number']}/proof-bundle").status_code == 401

            # Cross-tenant officer must be rejected with 403
            other_hdrs = create_user_and_login(client, AuthSession, "pb.other", "Education", ROLE_ISSUING_OFFICER)
            assert client.get(f"/api/v1/records/{rec['record_number']}/proof-bundle", headers=other_hdrs).status_code == 403

            # Public endpoints must never expose commitment_salt
            pub_list = client.get("/api/v1/records")
            assert pub_list.status_code == 200 and "commitment_salt" not in pub_list.text
            pub_one = client.get(f"/api/v1/records/{rec['record_number']}")
            assert pub_one.status_code == 200 and "commitment_salt" not in pub_one.text

            # Before checkpoint sync: checkpoint & witness_receipt must be None
            b1 = client.get(f"/api/v1/records/{rec['record_number']}/proof-bundle", headers=off_hdrs)
            assert b1.status_code == 200
            d1 = b1.json()
            assert d1["checkpoint"] is None and d1["witness_receipt"] is None

            # Sync checkpoint
            sync = client.post("/api/v1/checkpoints/sync", headers=aud_hdrs)
            assert sync.status_code == 200 and sync.json()["witness_accepted"] is True

            # After checkpoint sync: bundle includes checkpoint, witness_receipt, commitment_salt, and no secrets
            b2 = client.get(f"/api/v1/records/{rec['record_number']}/proof-bundle?download=true", headers=off_hdrs)
            assert b2.status_code == 200
            assert ".btl-proof.json" in b2.headers.get("content-disposition", "")
            raw_text = b2.text
            assert "private_key" not in raw_text.lower()
            assert DEV_FALLBACK_WITNESS_SECRET not in raw_text

            d2 = b2.json()
            assert d2["document_hash"] == rec["document_hash"]
            assert len(d2["canonical_payload"]["commitment_salt"]) == 64
            assert d2["checkpoint"]["checkpoint_seq"] == 1
            assert d2["witness_receipt"]["witness_signature_hex"]
            assert "factual truth" in d2["offline_limitations"].lower()

            # 404 for unknown record (authenticated)
            assert client.get("/api/v1/records/NONEXISTENT-999/proof-bundle", headers=off_hdrs).status_code == 404
    finally:
        authority_app.dependency_overrides.clear()
        witness_app.dependency_overrides.clear()
