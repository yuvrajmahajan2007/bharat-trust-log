import hashlib
from datetime import datetime, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.services.checkpoint import canonical_checkpoint_payload
from app.services.crypto import sha256_hex, sign_digest_hex
from app.services.merkle import (
    compute_merkle_root,
    compute_rfc9162_root,
    generate_rfc9162_consistency_proof,
)
from witness.models import WitnessAlert, WitnessBase, WitnessedCheckpoint
from witness.service import CheckpointSubmission, process_checkpoint_submission


def _make_leaves(n: int) -> list[str]:
    return [hashlib.sha256(f"p20-{i}".encode("utf-8")).hexdigest() for i in range(n)]


def _sub(
    log_id: str,
    seq: int,
    leaves: list[str],
    *,
    include_leaves: bool = True,
    rfc9162_root: str | None = None,
    prior_tree_size: int | None = None,
    prior_rfc9162_root: str | None = None,
    consistency_proof: list[str] | None = None,
) -> CheckpointSubmission:
    legacy_root = compute_merkle_root(leaves)
    ts = datetime.now(timezone.utc).isoformat()
    cp_hash = sha256_hex(canonical_checkpoint_payload(log_id, seq, len(leaves), legacy_root, ts))
    sig_hex, pub_hex = sign_digest_hex(cp_hash)
    return CheckpointSubmission(
        log_id=log_id,
        checkpoint_seq=seq,
        tree_size=len(leaves),
        merkle_root=legacy_root,
        timestamp=ts,
        checkpoint_hash=cp_hash,
        signature_hex=sig_hex,
        public_key_hex=pub_hex,
        leaf_hashes=leaves if include_leaves else None,
        rfc9162_root=rfc9162_root if rfc9162_root is not None else compute_rfc9162_root(leaves),
        prior_tree_size=prior_tree_size,
        prior_rfc9162_root=prior_rfc9162_root,
        consistency_proof=consistency_proof,
    )


def test_witness_persists_rfc9162_root_and_pins_prior_root(tmp_path):
    db_path = tmp_path / "witness_p20.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    WitnessBase.metadata.create_all(bind=engine)

    leaves = _make_leaves(6)
    auth_pub = sign_digest_hex(sha256_hex("probe"))[1]

    with SessionLocal() as db:
        s1 = _sub("p20-log", 1, leaves[:3], include_leaves=True)
        process_checkpoint_submission(db, s1, trusted_authority_pub_hex=auth_pub)

        persisted = db.query(WitnessedCheckpoint).filter_by(log_id="p20-log", tree_size=3).first()
        assert persisted is not None
        assert persisted.merkle_root == compute_rfc9162_root(leaves[:3])

        # Attempt compact transition 3 -> 6 with a forged prior_rfc9162_root
        forged_leaves = [hashlib.sha256(f"forged-{i}".encode("utf-8")).hexdigest() for i in range(6)]
        forged_proof = generate_rfc9162_consistency_proof(forged_leaves, 3)
        s_forged = _sub(
            "p20-log",
            2,
            forged_leaves,
            include_leaves=False,
            rfc9162_root=compute_rfc9162_root(forged_leaves),
            prior_tree_size=3,
            prior_rfc9162_root=compute_rfc9162_root(forged_leaves[:3]),
            consistency_proof=forged_proof,
        )
        with pytest.raises(Exception) as exc_info:
            process_checkpoint_submission(db, s_forged, trusted_authority_pub_hex=auth_pub)
        assert exc_info.value.status_code == 409

        alert = db.query(WitnessAlert).filter_by(alert_type="INCONSISTENT_PRIOR_RFC9162_ROOT").first()
        assert alert is not None

        # Valid compact transition 3 -> 6 using Witness-pinned root succeeds
        valid_proof = generate_rfc9162_consistency_proof(leaves, 3)
        s2 = _sub(
            "p20-log",
            2,
            leaves,
            include_leaves=False,
            prior_tree_size=3,
            prior_rfc9162_root=None,  # Witness uses its persisted rfc9162_root
            consistency_proof=valid_proof,
        )
        w2 = process_checkpoint_submission(db, s2, trusted_authority_pub_hex=auth_pub)
        assert w2.consistency_mode == "RFC9162_CONSISTENCY_VERIFIED"
        assert db.query(WitnessedCheckpoint).filter_by(log_id="p20-log", tree_size=6).first() is not None


def test_alembic_0002_rfc9162_authority_migration_isolated(monkeypatch, tmp_path):
    db_file = tmp_path / "alembic_0002.db"
    monkeypatch.setenv("ALEMBIC_DATABASE_URL", f"sqlite:///{db_file}")
    alembic_cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))

    command.upgrade(alembic_cfg, "head")
    eng = create_engine(f"sqlite:///{db_file}")
    cols = {c["name"] for c in inspect(eng).get_columns("signed_checkpoints")}
    assert "rfc9162_root" in cols
    eng.dispose()

    command.downgrade(alembic_cfg, "0001_initial")
    eng2 = create_engine(f"sqlite:///{db_file}")
    cols_after = {c["name"] for c in inspect(eng2).get_columns("signed_checkpoints")}
    assert "rfc9162_root" not in cols_after
    eng2.dispose()
