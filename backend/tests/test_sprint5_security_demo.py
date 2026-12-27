import hashlib
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.record import GovernmentRecord
from app.services.checkpoint import canonical_checkpoint_payload
from app.services.crypto import sha256_hex, sign_digest_hex
from app.services.integrity import run_full_log_integrity_audit
from app.services.merkle import compute_merkle_root, get_inclusion_proof, verify_inclusion_proof
from witness.crypto import sign_witness_receipt, verify_witness_receipt
from witness.models import WitnessAlert, WitnessBase
from witness.service import CheckpointSubmission, process_checkpoint_submission


def test_sprint5_isolated_security_demonstrations(tmp_path: Path):
    auth_db = tmp_path / "s5_auth.db"
    wit_db = tmp_path / "s5_wit.db"
    auth_eng = create_engine(f"sqlite:///{auth_db}", connect_args={"check_same_thread": False})
    wit_eng = create_engine(f"sqlite:///{wit_db}", connect_args={"check_same_thread": False})
    AuthSession = sessionmaker(autocommit=False, autoflush=False, bind=auth_eng)
    WitSession = sessionmaker(autocommit=False, autoflush=False, bind=wit_eng)
    Base.metadata.create_all(bind=auth_eng)
    WitnessBase.metadata.create_all(bind=wit_eng)

    from app.api.routes.records import _anchor_record_internal
    from app.schemas.record import RecordCreate

    with AuthSession() as adb:
        r1 = _anchor_record_internal(
            RecordCreate(
                title="Sprint 5 Security Demo Record 1",
                department="Revenue",
                category="Land Record",
                issued_by="Demo Officer",
                summary="Original clean synthetic record 1.",
            ),
            adb,
        )
        r2 = _anchor_record_internal(
            RecordCreate(
                title="Sprint 5 Security Demo Record 2",
                department="Revenue",
                category="Certificate",
                issued_by="Demo Officer",
                summary="Original clean synthetic record 2.",
            ),
            adb,
        )

        # Clean state -> HEALTHY
        status_clean, _, alerts_clean = run_full_log_integrity_audit(adb)
        assert status_clean == "HEALTHY" and alerts_clean == []

        # 1. Merkle inclusion proof tampering detection
        hashes = [r1.document_hash, r2.document_hash]
        root = compute_merkle_root(hashes)
        proof = get_inclusion_proof(hashes, 0)
        assert verify_inclusion_proof(r1.document_hash, proof, root) is True
        tampered_proof = [{"hash": "f" * 64, "position": proof[0]["position"]}]
        assert verify_inclusion_proof(r1.document_hash, tampered_proof, root) is False

        # 2. Invalid Ed25519 signature rejection
        rec2_db = adb.query(GovernmentRecord).filter_by(record_number=r2.record_number).first()
        orig_sig = rec2_db.signature_hex
        rec2_db.signature_hex = "0" * 128
        adb.commit()
        s_sig, _, a_sig = run_full_log_integrity_audit(adb)
        assert s_sig == "COMPROMISED"
        assert any(a.alert_type == "INVALID_ED25519_SIGNATURE" for a in a_sig)
        rec2_db.signature_hex = orig_sig
        adb.commit()

        # 3. Record data tampering detection
        rec1_db = adb.query(GovernmentRecord).filter_by(record_number=r1.record_number).first()
        rec1_db.summary = "MODIFIED_WITHOUT_REHASH"
        adb.commit()
        s_tamper, _, a_tamper = run_full_log_integrity_audit(adb)
        assert s_tamper == "COMPROMISED"
        assert any(a.alert_type == "HASH_TAMPERING_DETECTED" for a in a_tamper)

    # 4, 5, 6. Witness: Invalid checkpoint sig, Witness receipt failure, Rollback & Fork detection
    leaves_2 = [sha256_hex("l1"), sha256_hex("l2")]
    root_2 = compute_merkle_root(leaves_2)
    ts = datetime.now(timezone.utc).isoformat()
    cp_hash_2 = sha256_hex(canonical_checkpoint_payload("s5-log", 1, 2, root_2, ts))
    sig_2, auth_pub = sign_digest_hex(cp_hash_2)

    with WitSession() as wdb:
        # 4. Invalid checkpoint signature -> 400 + INVALID_CHECKPOINT_SIGNATURE
        with pytest.raises(HTTPException) as e_sig:
            process_checkpoint_submission(
                wdb,
                CheckpointSubmission(
                    log_id="s5-log",
                    checkpoint_seq=1,
                    tree_size=2,
                    merkle_root=root_2,
                    timestamp=ts,
                    checkpoint_hash=cp_hash_2,
                    signature_hex="a" * 128,
                    public_key_hex=auth_pub,
                    leaf_hashes=leaves_2,
                ),
                trusted_authority_pub_hex=auth_pub,
            )
        assert e_sig.value.status_code == 400
        assert wdb.query(WitnessAlert).filter_by(alert_type="INVALID_CHECKPOINT_SIGNATURE").first() is not None

        # Valid checkpoint accepted + Witness receipt verified
        accepted = process_checkpoint_submission(
            wdb,
            CheckpointSubmission(
                log_id="s5-log",
                checkpoint_seq=1,
                tree_size=2,
                merkle_root=root_2,
                timestamp=ts,
                checkpoint_hash=cp_hash_2,
                signature_hex=sig_2,
                public_key_hex=auth_pub,
                leaf_hashes=leaves_2,
            ),
            trusted_authority_pub_hex=auth_pub,
        )
        # 5. Witness receipt validation failure when signature tampered
        assert not verify_witness_receipt(
            log_id=accepted.log_id,
            checkpoint_seq=accepted.checkpoint_seq,
            tree_size=accepted.tree_size,
            merkle_root=accepted.merkle_root,
            checkpoint_hash=accepted.checkpoint_hash,
            accepted_at=accepted.accepted_at_iso,
            receipt_hash=accepted.receipt_hash,
            witness_signature_hex="0" * 128,
            witness_public_key_hex=accepted.witness_public_key_hex,
        )

        # 6a. Rollback detection (lower tree_size=1 after tree_size=2)
        root_1 = compute_merkle_root(leaves_2[:1])
        cp_hash_rb = sha256_hex(canonical_checkpoint_payload("s5-log", 2, 1, root_1, ts))
        sig_rb, _ = sign_digest_hex(cp_hash_rb)
        with pytest.raises(HTTPException) as e_rb:
            process_checkpoint_submission(
                wdb,
                CheckpointSubmission(
                    log_id="s5-log",
                    checkpoint_seq=2,
                    tree_size=1,
                    merkle_root=root_1,
                    timestamp=ts,
                    checkpoint_hash=cp_hash_rb,
                    signature_hex=sig_rb,
                    public_key_hex=auth_pub,
                    leaf_hashes=leaves_2[:1],
                ),
                trusted_authority_pub_hex=auth_pub,
            )
        assert e_rb.value.status_code == 409
        assert wdb.query(WitnessAlert).filter_by(alert_type="ROLLBACK_LOWER_TREE_SIZE").first() is not None

        # 6b. Fork detection (tree_size=3 with rewritten leaf 0)
        fork_leaves = [hashlib.sha256(b"forked").hexdigest(), leaves_2[1], sha256_hex("l3")]
        root_fork = compute_merkle_root(fork_leaves)
        cp_hash_fk = sha256_hex(canonical_checkpoint_payload("s5-log", 2, 3, root_fork, ts))
        sig_fk, _ = sign_digest_hex(cp_hash_fk)
        with pytest.raises(HTTPException) as e_fk:
            process_checkpoint_submission(
                wdb,
                CheckpointSubmission(
                    log_id="s5-log",
                    checkpoint_seq=2,
                    tree_size=3,
                    merkle_root=root_fork,
                    timestamp=ts,
                    checkpoint_hash=cp_hash_fk,
                    signature_hex=sig_fk,
                    public_key_hex=auth_pub,
                    leaf_hashes=fork_leaves,
                ),
                trusted_authority_pub_hex=auth_pub,
            )
        assert e_fk.value.status_code == 409
        assert wdb.query(WitnessAlert).filter_by(alert_type="INCONSISTENT_HISTORY_FORK").first() is not None
