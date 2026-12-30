from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, desc
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.models.record import GovernmentRecord
from app.services.auth import ROLE_ISSUING_OFFICER
from app.services.crypto import canonical_record_payload, sha256_hex
from tests.auth_helpers import create_user_and_login
from witness.app import app as witness_app, get_witness_db
from witness.crypto import get_witness_public_key_hex
from witness.models import WitnessBase


def _setup_authority_and_witness(tmp_path: Path, monkeypatch):
    auth_db_file = tmp_path / "auth_fixes.db"
    wit_db_file = tmp_path / "wit_fixes.db"

    auth_engine = create_engine(f"sqlite:///{auth_db_file}", connect_args={"check_same_thread": False})
    AuthSession = sessionmaker(autocommit=False, autoflush=False, bind=auth_engine)
    Base.metadata.create_all(bind=auth_engine)

    wit_engine = create_engine(f"sqlite:///{wit_db_file}", connect_args={"check_same_thread": False})
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_engine)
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

    app.dependency_overrides[get_db] = override_auth_db
    witness_app.dependency_overrides[get_witness_db] = override_wit_db

    wit_client = TestClient(witness_app)
    auth_client = TestClient(app)

    monkeypatch.setenv("WITNESS_PUBLIC_KEY_HEX", get_witness_public_key_hex())
    from app.core.config import get_settings
    get_settings.cache_clear()

    import app.api.routes.audit as audit_mod
    import app.api.routes.verify as verify_mod
    import app.services.retry_queue as rq_mod

    def _mock_fetch_status(_url: str, log_id=None):
        from app.services.service_auth import compute_hmac_headers
        settings = get_settings()
        headers = compute_hmac_headers(
            secret=settings.get_witness_shared_secret(),
            method="GET",
            path="/witness/status",
            body_bytes=b"",
        )
        params = {"log_id": log_id} if log_id else None
        r = wit_client.get("/witness/status", headers=headers, params=params)
        return r.json() if r.status_code == 200 else None

    def _mock_post(_url: str, payload: dict):
        import json
        from app.services.service_auth import compute_hmac_headers
        settings = get_settings()
        body_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        headers = compute_hmac_headers(
            secret=settings.get_witness_shared_secret(),
            method="POST",
            path="/witness/checkpoints",
            body_bytes=body_bytes,
        )
        headers["Content-Type"] = "application/json"
        return wit_client.post("/witness/checkpoints", content=body_bytes, headers=headers)

    monkeypatch.setattr(audit_mod, "_fetch_witness_status", _mock_fetch_status)
    monkeypatch.setattr(verify_mod, "_fetch_witness_status", _mock_fetch_status)
    monkeypatch.setattr(rq_mod, "default_post_to_witness", _mock_post)

    return auth_client, AuthSession, auth_engine, wit_engine


def test_rehash_and_resign_with_different_key_is_invalid(tmp_path, monkeypatch):
    client, AuthSession, auth_engine, wit_engine = _setup_authority_and_witness(tmp_path, monkeypatch)
    try:
        headers = create_user_and_login(
            client, AuthSession, "fix1_officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
        )
        res = client.post(
            "/api/v1/records",
            json={
                "title": "Fix 1 Record",
                "department": "State Revenue & Land Records",
                "category": "Land Extract",
                "issued_by": "Collector",
                "recipient_name": "Test Holder",
                "summary": "Original summary text",
            },
            headers=headers,
        )
        assert res.status_code == 201
        rec_num = res.json()["record_number"]

        # Confirm initially VALID with witness running
        v_ok = client.post("/api/v1/verify", json={"record_number": rec_num}).json()
        assert v_ok["verification_status"] == "VALID"
        assert v_ok["verified"] is True

        # Attacker edits summary, recomputes hash, and re-signs with attacker's own Ed25519 key
        db = AuthSession()
        rec = db.query(GovernmentRecord).filter(GovernmentRecord.record_number == rec_num).first()
        rec.summary = "Attacker altered summary"
        new_hash = sha256_hex(
            canonical_record_payload(
                record_number=rec.record_number,
                log_index=rec.log_index,
                title=rec.title,
                department=rec.department,
                category=rec.category,
                issued_by=rec.issued_by,
                recipient_name=rec.recipient_name,
                summary=rec.summary,
                metadata={},
                previous_hash=rec.previous_hash,
                record_action=rec.record_action,
                version=rec.version,
                parent_record_number=rec.parent_record_number,
                commitment_salt=rec.commitment_salt,
                claimed_issue_date=rec.claimed_issue_date,
            )
        )
        attacker_priv = ed25519.Ed25519PrivateKey.generate()
        attacker_pub_hex = attacker_priv.public_key().public_bytes(
            encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
        ).hex()
        rec.document_hash = new_hash
        rec.signature_hex = attacker_priv.sign(bytes.fromhex(new_hash)).hex()
        rec.public_key_hex = attacker_pub_hex
        db.commit()
        db.close()

        v_bad = client.post("/api/v1/verify", json={"record_number": rec_num}).json()
        assert v_bad["verification_status"] == "INVALID"
        assert v_bad["verified"] is False
        assert v_bad["signature_valid"] is False
    finally:
        app.dependency_overrides.clear()
        witness_app.dependency_overrides.clear()
        auth_engine.dispose()
        wit_engine.dispose()


def test_delete_last_record_after_issuing_triggers_audit_alert(tmp_path, monkeypatch):
    client, AuthSession, auth_engine, wit_engine = _setup_authority_and_witness(tmp_path, monkeypatch)
    try:
        headers = create_user_and_login(
            client, AuthSession, "fix2_officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
        )
        r1 = client.post(
            "/api/v1/records",
            json={
                "title": "First Record",
                "department": "State Revenue & Land Records",
                "category": "Land Extract",
                "issued_by": "Collector",
                "summary": "First synthetic record",
            },
            headers=headers,
        )
        r2 = client.post(
            "/api/v1/records",
            json={
                "title": "Second Record",
                "department": "State Revenue & Land Records",
                "category": "Land Extract",
                "issued_by": "Collector",
                "summary": "Second synthetic record",
            },
            headers=headers,
        )
        assert r1.status_code == 201 and r2.status_code == 201

        # Delete the last record right after issuing (auto-checkpoint already witnessed tree_size=2)
        db = AuthSession()
        last_rec = db.query(GovernmentRecord).order_by(desc(GovernmentRecord.log_index)).first()
        db.delete(last_rec)
        db.commit()
        db.close()

        audit = client.get("/api/v1/audit/summary").json()
        assert audit["integrity_status"] == "COMPROMISED"
        assert any(a["alert_type"] == "ROLLBACK_DETECTED" for a in audit["integrity_alerts"])
    finally:
        app.dependency_overrides.clear()
        witness_app.dependency_overrides.clear()
        auth_engine.dispose()
        wit_engine.dispose()


def test_holder_token_required_for_citizen_proof_bundle_download(tmp_path, monkeypatch):
    client, AuthSession, auth_engine, wit_engine = _setup_authority_and_witness(tmp_path, monkeypatch)
    try:
        headers = create_user_and_login(
            client, AuthSession, "fix3_officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
        )
        res = client.post(
            "/api/v1/records",
            json={
                "title": "Holder Token Cert",
                "department": "State Revenue & Land Records",
                "category": "Land Extract",
                "issued_by": "Collector",
                "recipient_name": "Asha Deshmukh",
                "summary": "Holder token test certificate",
            },
            headers=headers,
        )
        assert res.status_code == 201
        data = res.json()
        rec_num = data["record_number"]
        holder_token = data["holder_token"]
        assert holder_token and len(holder_token) >= 20
        assert f"token={holder_token}" in (data["qr_verification_url"] or "")

        # Public listing never exposes holder_token or recipient_name
        pub_rec = client.get(f"/api/v1/records/{rec_num}").json()
        assert "holder_token" not in pub_rec
        assert pub_rec["recipient_name"] is None

        # Clear officer auth cookie to act as unauthenticated citizen
        client.cookies.clear()

        # No token => 401 refused
        no_tok = client.get(f"/api/v1/records/{rec_num}/proof-bundle")
        assert no_tok.status_code == 401

        # Wrong token => 403 refused
        bad_tok = client.get(f"/api/v1/records/{rec_num}/proof-bundle?token=wrong-token-123")
        assert bad_tok.status_code == 403

        # Valid holder token => 200 allowed with canonical_payload
        ok_tok = client.get(f"/api/v1/records/{rec_num}/proof-bundle?token={holder_token}")
        assert ok_tok.status_code == 200
        bundle = ok_tok.json()
        assert bundle["canonical_payload"]["recipient_name"] == "Asha Deshmukh"
        assert len(bundle["canonical_payload"]["commitment_salt"]) == 64
    finally:
        app.dependency_overrides.clear()
        witness_app.dependency_overrides.clear()
        auth_engine.dispose()
        wit_engine.dispose()


def test_revoked_record_and_revocation_entry_report_revoked_and_unable_to_verify_when_witness_down(
    tmp_path, monkeypatch
):
    client, AuthSession, auth_engine, wit_engine = _setup_authority_and_witness(tmp_path, monkeypatch)
    try:
        headers = create_user_and_login(
            client, AuthSession, "fix4_officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
        )
        orig = client.post(
            "/api/v1/records",
            json={
                "title": "Licence To Revoke",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Issued before revocation",
            },
            headers=headers,
        ).json()
        rev = client.post(
            "/api/v1/records",
            json={
                "title": "Revocation of Licence",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Revoked due to synthetic audit",
                "record_action": "REVOKED",
                "parent_record_number": orig["record_number"],
            },
            headers=headers,
        ).json()
        assert rev["status"] == "REVOKED"

        v_orig = client.post("/api/v1/verify", json={"record_number": orig["record_number"]}).json()
        v_rev = client.post("/api/v1/verify", json={"record_number": rev["record_number"]}).json()
        assert v_orig["is_revoked"] is True
        assert v_orig["latest_version_action"] == "REVOKED"
        assert v_orig["witness_checkpoint_seq"] is not None
        assert v_orig["witness_tree_size"] is not None
        assert v_orig["witness_accepted_at"] is not None
        assert "REVOKED" in v_orig["reason"]
        assert v_rev["is_revoked"] is True
        assert v_rev["record"]["status"] == "REVOKED"
        assert "REVOKED" in v_rev["reason"]

        # Refusing AMENDED or REVOKED on an already revoked record (both parent and revocation entry)
        amend_after_rev = client.post(
            "/api/v1/records",
            json={
                "title": "Illegal Amendment After Revocation",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Should be refused",
                "record_action": "AMENDED",
                "parent_record_number": orig["record_number"],
            },
            headers=headers,
        )
        assert amend_after_rev.status_code == 409

        rev_of_rev = client.post(
            "/api/v1/records",
            json={
                "title": "Illegal Double Revocation",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Should be refused",
                "record_action": "REVOKED",
                "parent_record_number": rev["record_number"],
            },
            headers=headers,
        )
        assert rev_of_rev.status_code == 409

        # Even if a newer AMENDED child exists in DB alongside a REVOKED child, verify still reports is_revoked=True
        db = AuthSession()
        rev_row = db.query(GovernmentRecord).filter(GovernmentRecord.record_number == rev["record_number"]).first()
        rev_row.record_action = "AMENDED"
        rev_row.status = "VERIFIED"
        # Create an older REVOKED sibling reference by inserting/updating orig's first child scenario:
        # Mark rev_row back as REVOKED? Instead, add a synthetic AMENDED child at higher log_index:
        db.rollback()
        db.close()

        # Issue a second independent record, revoke it, then simulate an AMENDED child row in DB after revocation
        orig2 = client.post(
            "/api/v1/records",
            json={
                "title": "Licence Two",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Issued before revocation 2",
            },
            headers=headers,
        ).json()
        rev2 = client.post(
            "/api/v1/records",
            json={
                "title": "Revocation Two",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Revoked 2",
                "record_action": "REVOKED",
                "parent_record_number": orig2["record_number"],
            },
            headers=headers,
        ).json()
        db = AuthSession()
        # Temporarily insert a synthetic child row with record_action="AMENDED" pointing to orig2
        last_rec = db.query(GovernmentRecord).order_by(desc(GovernmentRecord.log_index)).first()
        db.add(
            GovernmentRecord(
                record_number="BTL-2026-099999",
                log_index=last_rec.log_index + 1,
                title="Post-Revocation Anomaly Amendment",
                department="State Revenue & Land Records",
                category="Licence",
                issued_by="Collector",
                summary="Anomaly row",
                metadata_json="{}",
                document_hash="d" * 64,
                commitment_salt="e" * 64,
                previous_hash=last_rec.document_hash,
                merkle_root_at_issue="f" * 64,
                signature_hex="1" * 128,
                public_key_hex="2" * 64,
                record_action="AMENDED",
                version=3,
                parent_record_number=orig2["record_number"],
                status="VERIFIED",
            )
        )
        db.commit()
        db.close()

        v_orig2 = client.post("/api/v1/verify", json={"record_number": orig2["record_number"]}).json()
        assert v_orig2["is_revoked"] is True
        assert "REVOKED" in v_orig2["reason"]
        assert rev2["record_number"] in v_orig2["reason"]

        # Full chain revocation: v1 (ISSUED) -> v2 (AMENDED, parent v1) -> v3 (REVOKED, parent v2)
        c_v1 = client.post(
            "/api/v1/records",
            json={
                "title": "Chain Root v1",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Chain v1 issued",
            },
            headers=headers,
        ).json()
        c_v2 = client.post(
            "/api/v1/records",
            json={
                "title": "Chain Amended v2",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Chain v2 amended",
                "record_action": "AMENDED",
                "parent_record_number": c_v1["record_number"],
            },
            headers=headers,
        ).json()
        c_v3 = client.post(
            "/api/v1/records",
            json={
                "title": "Chain Revoked v3",
                "department": "State Revenue & Land Records",
                "category": "Licence",
                "issued_by": "Collector",
                "summary": "Chain v3 revoked",
                "record_action": "REVOKED",
                "parent_record_number": c_v2["record_number"],
            },
            headers=headers,
        ).json()

        # Every record in the chain (v1, v2, v3) must report is_revoked=True
        for rn in (c_v1["record_number"], c_v2["record_number"], c_v3["record_number"]):
            vr = client.post("/api/v1/verify", json={"record_number": rn}).json()
            assert vr["is_revoked"] is True
            assert "REVOKED" in vr["reason"]

        # AMENDED or REVOKED on any record in the revoked chain (v1, v2, v3) must return 409
        for target_parent in (c_v1["record_number"], c_v2["record_number"], c_v3["record_number"]):
            for action in ("AMENDED", "REVOKED"):
                resp_409 = client.post(
                    "/api/v1/records",
                    json={
                        "title": f"Blocked {action} on {target_parent}",
                        "department": "State Revenue & Land Records",
                        "category": "Licence",
                        "issued_by": "Collector",
                        "summary": "Must be rejected with 409",
                        "record_action": action,
                        "parent_record_number": target_parent,
                    },
                    headers=headers,
                )
                assert resp_409.status_code == 409

        # Simulate Witness unreachable => UNABLE_TO_VERIFY (never verified=True)
        import app.api.routes.verify as verify_mod
        monkeypatch.setattr(verify_mod, "_fetch_witness_status", lambda *_args, **_kwargs: None)
        v_offline = client.post("/api/v1/verify", json={"record_number": orig["record_number"]}).json()
        assert v_offline["verification_status"] == "UNABLE_TO_VERIFY"
        assert v_offline["verified"] is False
    finally:
        app.dependency_overrides.clear()
        witness_app.dependency_overrides.clear()
        auth_engine.dispose()
        wit_engine.dispose()
