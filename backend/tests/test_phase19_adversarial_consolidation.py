import hashlib
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app as authority_app
from app.models.user import User
from app.services.auth import ROLE_ISSUING_OFFICER, hash_password
from app.services.checkpoint import canonical_checkpoint_payload
from app.services.crypto import sha256_hex, sign_digest_hex
from app.services.key_manager import LocalDevKeyProvider
from app.services.merkle import (
    compute_merkle_root,
    compute_rfc9162_root,
    generate_rfc9162_consistency_proof,
    verify_rfc9162_consistency_proof,
)
from witness.models import WitnessBase, WitnessedCheckpoint
from witness.service import CheckpointSubmission, process_checkpoint_submission


def _make_leaves(n: int, prefix: str = "adv") -> list[str]:
    return [hashlib.sha256(f"{prefix}-{i}".encode("utf-8")).hexdigest() for i in range(n)]


def test_revoked_session_rejected_after_logout(tmp_path):
    db_path = tmp_path / "auth_revoke.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        db.add(
            User(
                username="rev.officer",
                full_name="Revocation Test Officer",
                department="Revenue",
                role=ROLE_ISSUING_OFFICER,
                password_hash=hash_password("StrongPass!123"),
                is_active=True,
            )
        )
        db.commit()

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    authority_app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(authority_app) as client:
            login_resp = client.post(
                "/api/v1/auth/login",
                json={"username": "rev.officer", "password": "StrongPass!123"},
            )
            assert login_resp.status_code == 200
            token = login_resp.json()["access_token"]
            hdrs = {"Authorization": f"Bearer {token}"}

            assert client.get("/api/v1/auth/me", headers=hdrs).status_code == 200
            assert client.post("/api/v1/auth/logout", headers=hdrs).status_code == 200
            # Revoked token must be rejected
            assert client.get("/api/v1/auth/me", headers=hdrs).status_code == 401
    finally:
        authority_app.dependency_overrides.clear()


def test_legacy_root_versus_rfc9162_root_confusion_rejected():
    leaves = _make_leaves(7)
    rfc_3 = compute_merkle_root(leaves[:3])
    rfc_7 = compute_merkle_root(leaves)
    assert rfc_3 == compute_rfc9162_root(leaves[:3])
    assert rfc_7 == compute_rfc9162_root(leaves)
    proof = generate_rfc9162_consistency_proof(leaves, 3)

    assert verify_rfc9162_consistency_proof(3, 7, rfc_3, rfc_7, proof) is True
    # Substituting mismatched/tampered roots into RFC 9162 verifier must fail
    fake_3 = sha256_hex("legacy-padded-3")
    fake_7 = sha256_hex("legacy-padded-7")
    assert verify_rfc9162_consistency_proof(3, 7, fake_3, rfc_7, proof) is False
    assert verify_rfc9162_consistency_proof(3, 7, rfc_3, fake_7, proof) is False


def test_witness_cross_log_id_isolation(tmp_path):
    db_path = tmp_path / "witness_epoch.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    WitnessBase.metadata.create_all(bind=engine)

    leaves_a = _make_leaves(3, "epochA")
    leaves_b = _make_leaves(2, "epochB")
    auth_pub = sign_digest_hex(sha256_hex("probe"))[1]

    def _sub(log_id: str, seq: int, leaves: list[str]) -> CheckpointSubmission:
        root = compute_merkle_root(leaves)
        ts = datetime.now(timezone.utc).isoformat()
        cp_hash = sha256_hex(canonical_checkpoint_payload(log_id, seq, len(leaves), root, ts))
        sig_hex, pub_hex = sign_digest_hex(cp_hash)
        return CheckpointSubmission(
            log_id=log_id,
            checkpoint_seq=seq,
            tree_size=len(leaves),
            merkle_root=root,
            timestamp=ts,
            checkpoint_hash=cp_hash,
            signature_hex=sig_hex,
            public_key_hex=pub_hex,
            leaf_hashes=leaves,
            rfc9162_root=compute_rfc9162_root(leaves),
        )

    with SessionLocal() as db:
        process_checkpoint_submission(db, _sub("epoch-A", 1, leaves_a), trusted_authority_pub_hex=auth_pub)
        # New epoch-B starts at seq=1, tree_size=2 without erasing epoch-A
        process_checkpoint_submission(db, _sub("epoch-B", 1, leaves_b), trusted_authority_pub_hex=auth_pub)
        assert db.query(WitnessedCheckpoint).filter(WitnessedCheckpoint.log_id == "epoch-A").count() == 1
        assert db.query(WitnessedCheckpoint).filter(WitnessedCheckpoint.log_id == "epoch-B").count() == 1


def test_key_rotation_retains_historical_verification_and_blocks_retired_signing(tmp_path):
    provider = LocalDevKeyProvider(
        role="AUTHORITY",
        keystore_path=tmp_path / "keystore.json",
        app_env="development",
    )
    digest = sha256_hex("historical-record-v1")
    sig_v1, pub_v1, kid_v1 = provider.sign_digest(digest)
    assert kid_v1 == "auth-ed25519-v1"

    new_meta = provider.rotate_key()
    assert new_meta.key_id == "auth-ed25519-v2"
    assert new_meta.status == "ACTIVE"

    # Historical signature remains verifiable via retained public key
    assert provider.verify_digest(digest, sig_v1, key_id=kid_v1, public_key_hex=pub_v1) is True

    # Retired private key must not sign new digests
    with pytest.raises(ValueError):
        provider.sign_digest(sha256_hex("new-record"), key_id=kid_v1)
