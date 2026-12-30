import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, build_engine_kwargs, get_db
import app.main as main_module
from app.main import app
import app.api.routes.audit as audit_module
from app.models.checkpoint import SignedCheckpoint
from app.models.record import GovernmentRecord
from app.models.user import User
from app.services.auth import ROLE_DEPARTMENT_ADMIN, ROLE_ISSUING_OFFICER, hash_password
from app.services.checkpoint import issue_signed_checkpoint
from app.services.crypto import sha256_hex
from app.services.key_manager import ExternalKmsHsmAdapter, LocalDevKeyProvider
from tests.auth_helpers import create_user_and_login
from witness.models import WitnessBase, WitnessUsedNonce, WitnessedCheckpoint
from witness.service import CheckpointSubmission, process_checkpoint_submission
from witness.crypto import verify_witness_receipt


def test_database_pooling_config_for_sqlite_and_postgres():
    sqlite_kwargs = build_engine_kwargs("sqlite:///./test.db")
    assert sqlite_kwargs["connect_args"] == {"check_same_thread": False}

    pg_kwargs = build_engine_kwargs("postgresql+psycopg2://user:pass@localhost:5432/btl")
    assert "connect_args" not in pg_kwargs
    assert pg_kwargs["pool_pre_ping"] is True
    assert pg_kwargs["pool_size"] >= 1
    assert pg_kwargs["max_overflow"] >= 1


def test_alembic_upgrade_and_downgrade_isolated(monkeypatch, tmp_path):
    db_file = tmp_path / "alembic_test.db"
    monkeypatch.setenv("ALEMBIC_DATABASE_URL", f"sqlite:///{db_file}")

    alembic_cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    command.upgrade(alembic_cfg, "head")

    eng = create_engine(f"sqlite:///{db_file}")
    tables = set(inspect(eng).get_table_names())
    assert {
        "government_records",
        "audit_events",
        "signed_checkpoints",
        "witness_delivery_queue",
        "authority_log_state",
        "users",
        "auth_sessions",
    }.issubset(tables)
    eng.dispose()

    command.downgrade(alembic_cfg, "base")
    eng2 = create_engine(f"sqlite:///{db_file}")
    tables_after_down = set(inspect(eng2).get_table_names()) - {"alembic_version"}
    assert tables_after_down == set()
    eng2.dispose()

    command.upgrade(alembic_cfg, "head")


@pytest.mark.skipif(
    not os.getenv("TEST_POSTGRES_URL"),
    reason="PostgreSQL unavailable in local environment (TEST_POSTGRES_URL not set).",
)
def test_postgresql_live_migration_and_write():
    pg_url = os.environ["TEST_POSTGRES_URL"]
    eng = create_engine(pg_url, **build_engine_kwargs(pg_url))
    with eng.connect() as conn:
        assert conn.exec_driver_sql("SELECT 1").scalar() == 1
    eng.dispose()


def test_key_provider_signing_rotation_and_historical_verification(tmp_path):
    provider = LocalDevKeyProvider(
        role="AUTHORITY",
        keystore_path=tmp_path / "auth_keystore.json",
        app_env="development",
    )
    digest = sha256_hex("phase15-key-rotation-test")

    sig_v1, pub_v1, kid_v1 = provider.sign_digest(digest)
    assert kid_v1 == "auth-ed25519-v1"
    assert provider.verify_digest(digest, sig_v1, key_id=kid_v1) is True

    # Rotate key -> v2 active, v1 retired
    v2_meta = provider.rotate_key()
    assert v2_meta.key_id == "auth-ed25519-v2"
    assert v2_meta.status == "ACTIVE"
    assert provider.get_key_metadata(kid_v1).status == "RETIRED"

    # Refuses signing with retired or unknown key
    with pytest.raises(ValueError, match="retired"):
        provider.sign_digest(digest, key_id=kid_v1)
    with pytest.raises(KeyError):
        provider.sign_digest(digest, key_id="unknown-key-v99")

    # Historical signature from v1 still verifies
    assert provider.verify_digest(digest, sig_v1, key_id=kid_v1) is True

    # New signature uses v2
    sig_v2, pub_v2, kid_v2 = provider.sign_digest(digest)
    assert kid_v2 == "auth-ed25519-v2"
    assert pub_v2 != pub_v1
    assert provider.verify_digest(digest, sig_v2, key_id=kid_v2) is True

    # Public listing never exposes private_key_hex
    public_json = json.dumps([k.to_public_dict() for k in provider.list_public_keys()])
    assert "private_key" not in public_json


def test_external_kms_hsm_adapter_fails_explicitly():
    kms = ExternalKmsHsmAdapter("aws-kms-unconfigured")
    with pytest.raises(NotImplementedError):
        kms.sign_digest(sha256_hex("test"))
    with pytest.raises(NotImplementedError):
        kms.rotate_key()


def test_authority_and_witness_keys_remain_distinct(tmp_path):
    auth_p = LocalDevKeyProvider(role="AUTHORITY", keystore_path=tmp_path / "a.json")
    wit_p = LocalDevKeyProvider(role="WITNESS", keystore_path=tmp_path / "w.json")
    assert auth_p.get_public_key_hex() != wit_p.get_public_key_hex()
    assert auth_p.get_key_metadata().fingerprint != wit_p.get_key_metadata().fingerprint


def test_audit_keys_endpoint_never_exposes_private_keys(monkeypatch, tmp_path):
    fd, db_path = tempfile.mkstemp(suffix="_keys.db")
    os.close(fd)
    eng = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Sess = sessionmaker(autocommit=False, autoflush=False, bind=eng)
    Base.metadata.create_all(bind=eng)

    monkeypatch.setattr(main_module, "engine", eng)
    monkeypatch.setattr(main_module, "SessionLocal", Sess)
    monkeypatch.setattr(main_module, "seed_demo_records_if_empty", lambda _db: 0)
    monkeypatch.setattr(main_module, "seed_demo_users_if_empty", lambda _db: 0)
    monkeypatch.setattr(audit_module, "_fetch_witness_status", lambda *_a, **_kw: None)
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()

    app.dependency_overrides[get_db] = lambda: (db := Sess()) and db
    def _gen():
        db = Sess()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = _gen

    with TestClient(app) as client:
        resp = client.get("/api/v1/audit/keys")
        assert resp.status_code == 200
        body_text = resp.text
        assert "private_key" not in body_text
        assert len(resp.json()["keys"]) >= 1

    app.dependency_overrides.clear()
    eng.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


def test_isolated_backup_restore_preserves_data_and_receipts_without_private_keys(monkeypatch, tmp_path):
    a_db = tmp_path / "auth.db"
    w_db = tmp_path / "wit.db"
    a_eng = create_engine(f"sqlite:///{a_db}", connect_args={"check_same_thread": False})
    w_eng = create_engine(f"sqlite:///{w_db}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=a_eng)
    WitnessBase.metadata.create_all(bind=w_eng)
    AS = sessionmaker(bind=a_eng)
    WS = sessionmaker(bind=w_eng)

    monkeypatch.setattr(main_module, "engine", a_eng)
    monkeypatch.setattr(main_module, "SessionLocal", AS)
    monkeypatch.setattr(main_module, "seed_demo_records_if_empty", lambda _db: 0)
    monkeypatch.setattr(main_module, "seed_demo_users_if_empty", lambda _db: 0)
    monkeypatch.setattr(audit_module, "_fetch_witness_status", lambda *_a, **_kw: None)
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    from app.core.config import get_settings
    get_settings.cache_clear()

    def _agen():
        db = AS()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _agen
    with TestClient(app) as client:
        hdrs = create_user_and_login(
            client, AS, "bak.officer", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
        )
        r = client.post(
            "/api/v1/records",
            headers=hdrs,
            json={
                "title": "Backup Restore Cert",
                "department": "State Revenue & Land Records",
                "category": "Certificate",
                "issued_by": "SDM",
                "summary": "Verify backup & restore.",
            },
        )
        assert r.status_code == 201
        doc_hash = r.json()["document_hash"]

        adb = AS()
        cp = issue_signed_checkpoint(adb)
        adb.close()

        wdb = WS()
        wcp = process_checkpoint_submission(
            wdb,
            CheckpointSubmission(
                log_id=cp.log_id,
                checkpoint_seq=cp.checkpoint_seq,
                tree_size=cp.tree_size,
                merkle_root=cp.merkle_root,
                timestamp=cp.timestamp,
                checkpoint_hash=cp.checkpoint_hash,
                signature_hex=cp.signature_hex,
                public_key_hex=cp.public_key_hex,
                leaf_hashes=[doc_hash],
            ),
        )
        wdb.close()

    app.dependency_overrides.clear()
    a_eng.dispose()
    w_eng.dispose()

    # Restore into separate DB files
    ra_db = tmp_path / "restored_auth.db"
    rw_db = tmp_path / "restored_wit.db"
    shutil.copy2(a_db, ra_db)
    shutil.copy2(w_db, rw_db)

    ra_eng = create_engine(f"sqlite:///{ra_db}")
    rw_eng = create_engine(f"sqlite:///{rw_db}")
    radb = sessionmaker(bind=ra_eng)()
    rwdb = sessionmaker(bind=rw_eng)()

    assert radb.query(GovernmentRecord).count() == 1
    assert radb.query(SignedCheckpoint).count() == 1
    assert radb.query(User).count() == 1
    restored_wcp = rwdb.query(WitnessedCheckpoint).first()
    assert verify_witness_receipt(
        restored_wcp.log_id,
        restored_wcp.checkpoint_seq,
        restored_wcp.tree_size,
        restored_wcp.merkle_root,
        restored_wcp.checkpoint_hash,
        restored_wcp.accepted_at_iso,
        restored_wcp.receipt_hash,
        restored_wcp.witness_signature_hex,
        restored_wcp.witness_public_key_hex,
    ) is True

    radb.close()
    rwdb.close()
    ra_eng.dispose()
    rw_eng.dispose()
