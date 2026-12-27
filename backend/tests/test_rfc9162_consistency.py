import hashlib
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app as authority_app
from app.models.record import GovernmentRecord
from app.services.checkpoint import canonical_checkpoint_payload
from app.services.crypto import sha256_hex, sign_digest_hex
from app.services.merkle import (
    EMPTY_RFC9162_ROOT,
    compute_merkle_root,
    compute_rfc9162_root,
    generate_rfc9162_consistency_proof,
    verify_rfc9162_consistency_proof,
)
from witness.models import WitnessAlert, WitnessBase
from witness.service import CheckpointSubmission, process_checkpoint_submission


def _make_leaves(count: int, prefix: str = "rec") -> list[str]:
    return [hashlib.sha256(f"{prefix}-{i}".encode("utf-8")).hexdigest() for i in range(count)]


def test_rfc9162_empty_and_single_leaf_reference_vectors():
    # RFC 9162 Section 2.1.1: MTH({}) = SHA-256("")
    assert EMPTY_RFC9162_ROOT == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    assert compute_rfc9162_root([]) == EMPTY_RFC9162_ROOT

    # Single leaf: MTH({d0}) = SHA-256(0x00 || d0)
    d0 = hashlib.sha256(b"leaf-0").hexdigest()
    expected_single = hashlib.sha256(b"\x00" + bytes.fromhex(d0)).hexdigest()
    assert compute_rfc9162_root([d0]) == expected_single

    # 3-leaf unbalanced tree: MTH({d0, d1, d2}) = H(0x01 || MTH({d0,d1}) || MTH({d2}))
    d1 = hashlib.sha256(b"leaf-1").hexdigest()
    d2 = hashlib.sha256(b"leaf-2").hexdigest()
    l0 = hashlib.sha256(b"\x00" + bytes.fromhex(d0)).digest()
    l1 = hashlib.sha256(b"\x00" + bytes.fromhex(d1)).digest()
    l2 = hashlib.sha256(b"\x00" + bytes.fromhex(d2)).digest()
    n01 = hashlib.sha256(b"\x01" + l0 + l1).digest()
    expected_three = hashlib.sha256(b"\x01" + n01 + l2).hexdigest()
    assert compute_rfc9162_root([d0, d1, d2]) == expected_three
    # Unified compute_merkle_root must match RFC 9162 MTH exactly
    assert compute_merkle_root([d0, d1, d2]) == expected_three


def test_rfc9162_exhaustive_valid_growth_and_equal_sizes():
    leaves = _make_leaves(16)
    roots = [compute_rfc9162_root(leaves[:n]) for n in range(17)]

    for m in range(17):
        for n in range(m, 17):
            proof = generate_rfc9162_consistency_proof(leaves[:n], m)
            assert verify_rfc9162_consistency_proof(
                first_size=m,
                second_size=n,
                first_root=roots[m],
                second_root=roots[n],
                proof=proof,
            ), f"Failed valid consistency proof for {m} -> {n}"

            if m == 0 or m == n:
                assert proof == []


def test_rfc9162_rejects_tampered_roots_malformed_proofs_and_wrong_sizes():
    leaves = _make_leaves(11)
    first_size, second_size = 5, 11  # non-power-of-two -> non-power-of-two
    first_root = compute_rfc9162_root(leaves[:first_size])
    second_root = compute_rfc9162_root(leaves[:second_size])
    proof = generate_rfc9162_consistency_proof(leaves, first_size)
    assert len(proof) >= 2

    # Tampered roots
    bad_first = ("0" if first_root[0] != "0" else "1") + first_root[1:]
    bad_second = ("0" if second_root[0] != "0" else "1") + second_root[1:]
    assert not verify_rfc9162_consistency_proof(first_size, second_size, bad_first, second_root, proof)
    assert not verify_rfc9162_consistency_proof(first_size, second_size, first_root, bad_second, proof)

    # Empty-tree tampered first_root
    assert not verify_rfc9162_consistency_proof(0, 5, bad_first, compute_rfc9162_root(leaves[:5]), [])

    # Modified, missing, extra, and reordered proof nodes
    tampered_proof = list(proof)
    tampered_proof[0] = ("a" if tampered_proof[0][0] != "a" else "b") + tampered_proof[0][1:]
    assert not verify_rfc9162_consistency_proof(first_size, second_size, first_root, second_root, tampered_proof)
    assert not verify_rfc9162_consistency_proof(first_size, second_size, first_root, second_root, proof[:-1])
    assert not verify_rfc9162_consistency_proof(first_size, second_size, first_root, second_root, proof + [proof[-1]])
    assert not verify_rfc9162_consistency_proof(first_size, second_size, first_root, second_root, list(reversed(proof)))
    assert not verify_rfc9162_consistency_proof(first_size, second_size, first_root, second_root, ["not-hex"])

    # Wrong sizes / rollback
    assert not verify_rfc9162_consistency_proof(second_size, first_size, second_root, first_root, proof)
    assert not verify_rfc9162_consistency_proof(-1, second_size, first_root, second_root, proof)
    assert not verify_rfc9162_consistency_proof(first_size + 1, second_size, first_root, second_root, proof)
    assert not verify_rfc9162_consistency_proof(first_size, second_size + 6, first_root, second_root, proof)
    assert not verify_rfc9162_consistency_proof(first_size, second_size - 4, first_root, second_root, proof)


def test_rfc9162_rejects_forked_histories():
    leaves_a = _make_leaves(9, prefix="branchA")
    leaves_b = list(leaves_a)
    leaves_b[2] = hashlib.sha256(b"rewritten-leaf-2").hexdigest()

    root_a_5 = compute_rfc9162_root(leaves_a[:5])
    root_b_9 = compute_rfc9162_root(leaves_b[:9])
    proof_b = generate_rfc9162_consistency_proof(leaves_b, 5)
    assert not verify_rfc9162_consistency_proof(5, 9, root_a_5, root_b_9, proof_b)


def _signed_submission(
    log_id: str,
    seq: int,
    leaves: list[str],
    *,
    include_leaves: bool = True,
    prior_tree_size: int | None = None,
    prior_rfc9162_root: str | None = None,
    consistency_proof: list[str] | None = None,
) -> CheckpointSubmission:
    legacy_root = compute_merkle_root(leaves)
    rfc_root = compute_rfc9162_root(leaves)
    ts = datetime.now(timezone.utc).isoformat()
    canonical = canonical_checkpoint_payload(log_id, seq, len(leaves), legacy_root, ts)
    cp_hash = sha256_hex(canonical)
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
        rfc9162_root=rfc_root,
        prior_tree_size=prior_tree_size,
        prior_rfc9162_root=prior_rfc9162_root,
        consistency_proof=consistency_proof,
    )


def test_witness_integration_rfc9162_compact_and_tampered_proof_rejected(tmp_path):
    db_path = tmp_path / "witness_rfc9162.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    WitnessBase.metadata.create_all(bind=engine)

    leaves_7 = _make_leaves(7)
    auth_pub = sign_digest_hex(sha256_hex("probe"))[1]

    with SessionLocal() as db:
        # Checkpoint 1 at size 3 (non-power-of-two)
        sub1 = _signed_submission("rfc-log", 1, leaves_7[:3], include_leaves=True)
        w1 = process_checkpoint_submission(db, sub1, trusted_authority_pub_hex=auth_pub)
        assert w1.consistency_mode == "PREFIX_ROOT_VERIFIED"

        # Checkpoint 2 at size 7 using compact O(log N) RFC 9162 proof (no leaf_hashes sent)
        proof_3_to_7 = generate_rfc9162_consistency_proof(leaves_7, 3)
        sub2 = _signed_submission(
            "rfc-log",
            2,
            leaves_7,
            include_leaves=False,
            prior_tree_size=3,
            prior_rfc9162_root=compute_rfc9162_root(leaves_7[:3]),
            consistency_proof=proof_3_to_7,
        )
        w2 = process_checkpoint_submission(db, sub2, trusted_authority_pub_hex=auth_pub)
        assert w2.consistency_mode == "RFC9162_CONSISTENCY_VERIFIED"

        # Tampered proof at Checkpoint 3 (size 9) must be rejected with 409 + alert
        leaves_9 = _make_leaves(9)
        bad_proof = generate_rfc9162_consistency_proof(leaves_9, 7)
        bad_proof[0] = ("f" if bad_proof[0][0] != "f" else "0") + bad_proof[0][1:]
        sub3 = _signed_submission(
            "rfc-log",
            3,
            leaves_9,
            include_leaves=False,
            prior_tree_size=7,
            prior_rfc9162_root=compute_rfc9162_root(leaves_7),
            consistency_proof=bad_proof,
        )
        with pytest.raises(Exception) as exc_info:
            process_checkpoint_submission(db, sub3, trusted_authority_pub_hex=auth_pub)
        assert exc_info.value.status_code == 409

        alert = (
            db.query(WitnessAlert)
            .filter(WitnessAlert.alert_type == "RFC9162_CONSISTENCY_PROOF_FAILED")
            .first()
        )
        assert alert is not None and alert.severity == "HIGH"


def test_auditor_consistency_endpoint(tmp_path):
    db_path = tmp_path / "audit_rfc9162.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        for idx, h in enumerate(_make_leaves(5)):
            db.add(
                GovernmentRecord(
                    record_number=f"BTL-RFC-{idx+1:04d}",
                    log_index=idx,
                    title=f"Synthetic Record {idx+1}",
                    department="Revenue",
                    category="Certificate",
                    issued_by="Demo Officer",
                    summary="Synthetic test record",
                    metadata_json="{}",
                    previous_hash="0" * 64 if idx == 0 else "1" * 64,
                    merkle_root_at_issue=h,
                    document_hash=h,
                    signature_hex="0" * 128,
                    public_key_hex="0" * 64,
                    record_action="ISSUED",
                    version=1,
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
            resp = client.get("/api/v1/audit/consistency?first_size=3&second_size=5")
            assert resp.status_code == 200
            data = resp.json()
            assert data["algorithm"] == "RFC_9162_SHA256"
            assert data["verified"] is True
            assert data["first_size"] == 3 and data["second_size"] == 5
            assert len(data["proof"]) > 0
    finally:
        authority_app.dependency_overrides.clear()


def test_unified_rfc9162_inclusion_and_consistency_across_sizes():
    from app.services.merkle import (
        compute_merkle_root,
        get_inclusion_proof,
        verify_inclusion_proof,
    )

    leaves = [hashlib.sha256(f"unified-{i}".encode("utf-8")).hexdigest() for i in range(9)]
    for size in (1, 2, 3, 5, 8, 9):
        sub = leaves[:size]
        root = compute_merkle_root(sub)
        assert root == compute_rfc9162_root(sub)
        for idx in range(size):
            proof = get_inclusion_proof(sub, idx)
            assert verify_inclusion_proof(sub[idx], proof, root, index=idx, tree_size=size) is True
            # Tampered leaf, wrong index, or wrong tree_size must fail
            tampered_leaf = ("0" if sub[idx][0] != "0" else "1") + sub[idx][1:]
            assert verify_inclusion_proof(tampered_leaf, proof, root, index=idx, tree_size=size) is False
            if size > 1:
                assert verify_inclusion_proof(sub[idx], proof, root, index=(idx + 1) % size, tree_size=size) is False
            assert verify_inclusion_proof(sub[idx], proof, root, index=idx, tree_size=size * 2) is False

        if size < 9:
            c_proof = generate_rfc9162_consistency_proof(leaves, size)
            assert verify_rfc9162_consistency_proof(
                size, 9, root, compute_merkle_root(leaves), c_proof
            ) is True
