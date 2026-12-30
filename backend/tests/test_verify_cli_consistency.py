import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import DEV_FALLBACK_WITNESS_SECRET
from app.core.database import Base, get_db
from app.main import app as authority_app
from app.services.auth import ROLE_ISSUING_OFFICER
from app.services.service_auth import compute_hmac_headers
from scripts.verify_cli import main as verify_cli_main, verify_proof_bundle
from tests.auth_helpers import create_user_and_login
from witness.app import app as witness_app, get_witness_db
from witness.models import WitnessBase


def _build_real_signed_bundle(tmp_path: Path, monkeypatch) -> dict:
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "true")
    auth_db = tmp_path / "cli_auth.db"
    wit_db = tmp_path / "cli_wit.db"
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

    import app.api.routes.audit as audit_module
    import app.services.retry_queue as rq_module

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

            off_hdrs = create_user_and_login(client, AuthSession, "cli.officer", "Revenue", ROLE_ISSUING_OFFICER)
            rec = client.post(
                "/api/v1/records",
                headers=off_hdrs,
                json={
                    "title": "CLI Consistency Test Record",
                    "department": "Revenue",
                    "category": "Certificate",
                    "issued_by": "CLI QA Officer",
                    "summary": "Bundle metadata cross-validation test.",
                },
            ).json()

            resp = client.get(
                f"/api/v1/records/{rec['record_number']}/proof-bundle",
                headers=off_hdrs,
            )
            assert resp.status_code == 200
            return resp.json()
    finally:
        authority_app.dependency_overrides.clear()
        witness_app.dependency_overrides.clear()


def test_verify_cli_original_bundle_valid_and_mismatches_invalid(tmp_path: Path, monkeypatch):
    bundle = _build_real_signed_bundle(tmp_path, monkeypatch)
    auth_pub = bundle["public_key_hex"]
    wit_pub = bundle["witness_receipt"]["witness_public_key_hex"]

    # 1. Original untouched bundle must pass
    ok, results, _ = verify_proof_bundle(bundle, authority_pub_key=auth_pub, witness_pub_key=wit_pub)
    assert ok is True
    consistency = dict((name, (st, detail)) for name, st, detail in results)["5. Bundle Metadata Consistency"]
    assert consistency[0] == "PASS"

    bundle_path = tmp_path / "valid.btl-proof.json"
    bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
    assert verify_cli_main([str(bundle_path), "--authority-pub-key", auth_pub, "--witness-pub-key", wit_pub]) == 0

    # 2. Mutating each duplicated field must fail with INVALID
    mutations = [
        ("record_number", lambda b: b.__setitem__("record_number", "BTL-9999-FAKE")),
        ("log_index", lambda b: b.__setitem__("log_index", int(b["log_index"]) + 1)),
        ("version", lambda b: b.__setitem__("version", int(b["version"]) + 1)),
        ("tree_size", lambda b: b.__setitem__("tree_size", int(b["tree_size"]) + 1)),
        ("log_id", lambda b: b.__setitem__("log_id", "forged-log-id")),
        ("witness_receipt.tree_size", lambda b: b["witness_receipt"].__setitem__("tree_size", int(b["witness_receipt"]["tree_size"]) + 1)),
        ("witness_receipt.log_id", lambda b: b["witness_receipt"].__setitem__("log_id", "forged-witness-log")),
        ("witness_receipt.checkpoint_seq", lambda b: b["witness_receipt"].__setitem__("checkpoint_seq", int(b["witness_receipt"]["checkpoint_seq"]) + 1)),
    ]

    for field_name, mutate in mutations:
        tampered = copy.deepcopy(bundle)
        mutate(tampered)
        ok_t, res_t, _ = verify_proof_bundle(tampered, authority_pub_key=auth_pub, witness_pub_key=wit_pub)
        assert ok_t is False, f"Expected INVALID when mutating {field_name}"
        cons_t = dict((name, (st, detail)) for name, st, detail in res_t)["5. Bundle Metadata Consistency"]
        assert cons_t[0] == "FAIL", f"Expected consistency FAIL for {field_name}"
        assert "Inconsistent bundle metadata" in cons_t[1]

        bad_path = tmp_path / f"bad_{field_name.replace('.', '_')}.btl-proof.json"
        bad_path.write_text(json.dumps(tampered), encoding="utf-8")
        assert verify_cli_main([str(bad_path), "--authority-pub-key", auth_pub, "--witness-pub-key", wit_pub]) == 1
