from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.models.checkpoint import SignedCheckpoint
from app.models.record import GovernmentRecord
from app.services.auth import ROLE_ISSUING_OFFICER
from app.core.config import Settings
from app.services.checkpoint import (
    canonical_checkpoint_payload,
    get_trusted_authority_public_keys,
    issue_signed_checkpoint,
    parse_checkpoint_timestamp_utc,
    validate_checkpoint,
)
from app.services.crypto import sha256_hex, sign_digest_hex
from app.services.merkle import compute_merkle_root
from app.services.integrity import evaluate_backdating_discrepancy, run_full_log_integrity_audit
from scripts.verify_cli import verify_proof_bundle
from tests.auth_helpers import create_user_and_login
from tests.conftest import attach_isolated_witness


def _isolated_client(tmp_path: Path):
    db_file = tmp_path / "backdating_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSessionLocal, engine


def _issue_record(client: TestClient, headers: dict, title: str, claimed_issue_date: str | None = None):
    payload = {
        "title": title,
        "department": "State Revenue & Land Records",
        "category": "Land Extract",
        "issued_by": "District Collector (Test)",
        "recipient_name": "Synthetic Citizen",
        "summary": f"Synthetic summary for {title}",
        "metadata": {"parcel": "12/B"},
    }
    if claimed_issue_date is not None:
        payload["claimed_issue_date"] = claimed_issue_date
    res = client.post("/api/v1/records", json=payload, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def test_backdating_matching_and_within_tolerance_dates(tmp_path, monkeypatch):
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_1", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        today_ist = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
        rec_same = _issue_record(client, headers, "Matching Date Record", today_ist.isoformat())
        rec_tol = _issue_record(client, headers, "Within Tolerance Record", (today_ist - timedelta(days=1)).isoformat())

        v1 = client.post("/api/v1/verify", json={"record_number": rec_same["record_number"]}).json()
        v2 = client.post("/api/v1/verify", json={"record_number": rec_tol["record_number"]}).json()
        assert v1["verified"] is True
        assert v1["date_verification_status"] == "WITHIN_TOLERANCE"
        assert v2["verified"] is True
        assert v2["date_verification_status"] == "WITHIN_TOLERANCE"

        status, _, alerts = run_full_log_integrity_audit(db)
        assert status == "HEALTHY"
        assert not any(a.alert_type == "CLAIMED_ISSUE_DATE_PRECEDES_LOG_DATE" for a in alerts)
        db.close()
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()


def test_backdating_discrepancy_alert_and_checkpoint_vs_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_2", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        old_date = (datetime.now(timezone.utc).date() - timedelta(days=15)).isoformat()
        rec = _issue_record(client, headers, "Backdated Certificate", old_date)

        # Before checkpointing: weaker server_created_at source (UNABLE_TO_VERIFY until witnessed)
        v_pre = client.post("/api/v1/verify", json={"record_number": rec["record_number"]}).json()
        assert v_pre["verification_status"] == "UNABLE_TO_VERIFY"
        assert v_pre["date_verification_status"] == "SUSPICIOUS_BACKDATING_REVIEW_REQUIRED"
        assert v_pre["date_discrepancy_days"] >= 14
        assert "server_created_at" in v_pre["date_timestamp_source"]

        # Issue checkpoint: strongest first_checkpoint_seq source
        cp = issue_signed_checkpoint(db)
        status, _, alerts = run_full_log_integrity_audit(db)
        assert status == "HEALTHY"  # Suspicious review alert, not automatic fraud/compromise
        bd_alerts = [a for a in alerts if a.alert_type == "CLAIMED_ISSUE_DATE_PRECEDES_LOG_DATE"]
        assert len(bd_alerts) == 1
        assert bd_alerts[0].severity == "MEDIUM"
        assert bd_alerts[0].record_number == rec["record_number"]
        assert bd_alerts[0].claimed_issue_date == old_date
        assert bd_alerts[0].timestamp_source == f"first_checkpoint_seq_{cp.checkpoint_seq}"
        assert bd_alerts[0].discrepancy_days >= 14
        db.close()
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()


def test_tampering_with_claimed_issue_date_detected(tmp_path):
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_3", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        today_str = datetime.now(timezone.utc).date().isoformat()
        rec = _issue_record(client, headers, "Tamper Date Test", today_str)

        db_rec = db.query(GovernmentRecord).filter(GovernmentRecord.record_number == rec["record_number"]).first()
        assert db_rec is not None
        db_rec.claimed_issue_date = date(2020, 1, 1)
        db.commit()

        status, _, alerts = run_full_log_integrity_audit(db)
        assert status == "COMPROMISED"
        assert any(a.alert_type == "HASH_TAMPERING_DETECTED" for a in alerts)

        v_res = client.post("/api/v1/verify", json={"record_number": rec["record_number"]}).json()
        assert v_res["verified"] is False
        db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_legacy_record_without_claimed_issue_date_and_timezone_boundaries(tmp_path, monkeypatch):
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_4", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        rec_no_date = _issue_record(client, headers, "Legacy No Date Record", None)
        v_res = client.post("/api/v1/verify", json={"record_number": rec_no_date["record_number"]}).json()
        assert v_res["verified"] is True
        assert v_res["date_verification_status"] == "NOT_PERFORMED"
        assert v_res["record"]["claimed_issue_date"] is None

        # Timezone boundary: 2026-12-30T20:00:00Z is 2026-12-31 in Asia/Kolkata (+05:30)
        db_rec = db.query(GovernmentRecord).filter(GovernmentRecord.record_number == rec_no_date["record_number"]).first()
        assert db_rec is not None
        db_rec.claimed_issue_date = date(2026, 12, 30)
        # Really signed checkpoint with a fixed timestamp
        root = compute_merkle_root([db_rec.document_hash])
        ts = "2026-12-30T20:00:00+00:00"
        cp_hash = sha256_hex(canonical_checkpoint_payload("tz-test", 1, 1, root, ts))
        sig_hex, pub_hex = sign_digest_hex(cp_hash)
        cp = SignedCheckpoint(
            log_id="tz-test",
            checkpoint_seq=1,
            tree_size=1,
            merkle_root=root,
            timestamp=ts,
            checkpoint_hash=cp_hash,
            signature_hex=sig_hex,
            public_key_hex=pub_hex,
            signing_key_id="auth-ed25519-v1",
        )
        hashes = [db_rec.document_hash]
        _, status_utc, days_utc, _ = evaluate_backdating_discrepancy(db_rec, [cp], "UTC", 0, hashes, "tz-test")
        _, status_ist, days_ist, _ = evaluate_backdating_discrepancy(db_rec, [cp], "Asia/Kolkata", 0, hashes, "tz-test")
        assert days_utc == 0 and status_utc == "WITHIN_TOLERANCE"
        assert days_ist == 1 and status_ist == "SUSPICIOUS_BACKDATING_REVIEW_REQUIRED"
        db.close()
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()


def test_proof_bundle_with_claimed_issue_date_verifies_offline(tmp_path):
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_5", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        today_str = datetime.now(timezone.utc).date().isoformat()
        rec = _issue_record(client, headers, "Proof Bundle Date Record", today_str)
        issue_signed_checkpoint(db)

        bundle_res = client.get(f"/api/v1/records/{rec['record_number']}/proof-bundle", headers=headers)
        assert bundle_res.status_code == 200, bundle_res.text
        bundle = bundle_res.json()
        assert bundle["canonical_payload"]["claimed_issue_date"] == today_str

        ok, results, _ = verify_proof_bundle(bundle, authority_pub_key=bundle["public_key_hex"])
        assert ok is True, results
        db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


@pytest.mark.parametrize("attack", ["edited_timestamp", "wrong_key", "wrong_root"])
def test_forged_checkpoint_is_not_used_for_backdating(tmp_path, monkeypatch, attack):
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_6", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        old = datetime.now(timezone.utc) - timedelta(days=15)
        rec = _issue_record(client, headers, "Forged Checkpoint Record", old.date().isoformat())
        cp = issue_signed_checkpoint(db)

        if attack == "edited_timestamp":
            cp.timestamp = old.isoformat()
        else:
            if attack == "wrong_key":
                key = Ed25519PrivateKey.generate()
                cp.timestamp = old.isoformat()
            else:
                cp.merkle_root = "0" * 64
            cp.checkpoint_hash = sha256_hex(canonical_checkpoint_payload(
                cp.log_id, cp.checkpoint_seq, cp.tree_size, cp.merkle_root, cp.timestamp
            ))
            if attack == "wrong_key":
                cp.signature_hex = key.sign(bytes.fromhex(cp.checkpoint_hash)).hex()
                cp.public_key_hex = key.public_key().public_bytes_raw().hex()
            else:
                cp.signature_hex, cp.public_key_hex = sign_digest_hex(cp.checkpoint_hash)
        db.commit()

        status, _, alerts = run_full_log_integrity_audit(db)
        assert status == "COMPROMISED"
        assert any(a.alert_type == "INVALID_SIGNED_CHECKPOINT" and a.severity == "HIGH" for a in alerts)

        res = client.post("/api/v1/verify", json={"record_number": rec["record_number"]}).json()
        assert res["date_verification_status"] == "CHECKPOINT_VALIDATION_FAILED"
        db.close()
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()


@pytest.mark.parametrize("bad_ts", ["not-a-timestamp", "", "2026-12-30T20:00:00", "2026-12-30"])
def test_signed_checkpoint_with_malformed_or_missing_timestamp_fails_closed(tmp_path, monkeypatch, bad_ts):
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_ts", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        today_str = datetime.now(timezone.utc).date().isoformat()
        rec = _issue_record(client, headers, "Malformed Timestamp CP Record", today_str)
        cp = issue_signed_checkpoint(db)

        # Re-sign checkpoint legitimately with malformed or empty timestamp
        cp.timestamp = bad_ts
        cp.checkpoint_hash = sha256_hex(canonical_checkpoint_payload(
            cp.log_id, cp.checkpoint_seq, cp.tree_size, cp.merkle_root, cp.timestamp
        ))
        cp.signature_hex, cp.public_key_hex = sign_digest_hex(cp.checkpoint_hash)
        db.commit()

        status, _, alerts = run_full_log_integrity_audit(db)
        assert status == "COMPROMISED"
        assert any(
            a.alert_type == "INVALID_SIGNED_CHECKPOINT"
            and a.severity == "HIGH"
            and "missing or malformed" in a.message
            for a in alerts
        )

        # Must fail closed — never silently fall back to record.created_at
        res = client.post("/api/v1/verify", json={"record_number": rec["record_number"]}).json()
        assert res["date_verification_status"] == "CHECKPOINT_VALIDATION_FAILED"
        db.close()
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()


def test_signed_checkpoint_future_clock_skew_boundaries(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_skew", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        now = datetime.now(timezone.utc)
        rec = _issue_record(client, headers, "Clock Skew CP Record", now.date().isoformat())
        cp = issue_signed_checkpoint(db)
        hashes = [rec["document_hash"]]
        trusted = get_trusted_authority_public_keys()

        def resign_at(ts_dt: datetime) -> None:
            cp.timestamp = ts_dt.isoformat()
            cp.checkpoint_hash = sha256_hex(canonical_checkpoint_payload(
                cp.log_id, cp.checkpoint_seq, cp.tree_size, cp.merkle_root, cp.timestamp
            ))
            cp.signature_hex, cp.public_key_hex = sign_digest_hex(cp.checkpoint_hash)
            db.commit()

        # 1. Existing historical timestamp (past) remains valid
        resign_at(now - timedelta(days=30))
        assert validate_checkpoint(cp, hashes, cp.log_id, trusted, now_utc=now) is None

        # 2. Slight future drift within allowed 300s clock skew remains valid
        resign_at(now + timedelta(seconds=60))
        assert validate_checkpoint(cp, hashes, cp.log_id, trusted, now_utc=now) is None
        status_ok, _, alerts_ok = run_full_log_integrity_audit(db)
        assert status_ok == "HEALTHY"
        assert not any(a.alert_type == "INVALID_SIGNED_CHECKPOINT" for a in alerts_ok)

        # 3. Future timestamp beyond allowed 300s tolerance fails closed
        resign_at(now + timedelta(seconds=600))
        reason = validate_checkpoint(cp, hashes, cp.log_id, trusted, now_utc=now)
        assert reason is not None and "future clock skew" in reason

        status_bad, _, alerts_bad = run_full_log_integrity_audit(db)
        assert status_bad == "COMPROMISED"
        assert any(a.alert_type == "INVALID_SIGNED_CHECKPOINT" and a.severity == "HIGH" for a in alerts_bad)
        res = client.post("/api/v1/verify", json={"record_number": rec["record_number"]}).json()
        assert res["date_verification_status"] == "CHECKPOINT_VALIDATION_FAILED"
        db.close()
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()


def test_negative_future_skew_configuration_rejected(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="CHECKPOINT_MAX_FUTURE_SKEW_SECONDS must be >= 0"):
        Settings(CHECKPOINT_MAX_FUTURE_SKEW_SECONDS=-1)

    monkeypatch.setenv("AUTO_CHECKPOINT_ON_RECORD_ISSUE", "false")
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    client, SessionLocal, engine = _isolated_client(tmp_path)
    try:
        db = SessionLocal()
        headers = create_user_and_login(
            client, SessionLocal, username="bd_officer_neg", role=ROLE_ISSUING_OFFICER, department="State Revenue & Land Records"
        )
        rec = _issue_record(client, headers, "Neg Skew CP Record", datetime.now(timezone.utc).date().isoformat())
        cp = issue_signed_checkpoint(db)
        with pytest.raises(ValueError, match="CHECKPOINT_MAX_FUTURE_SKEW_SECONDS must be >= 0"):
            validate_checkpoint(
                cp,
                [rec["document_hash"]],
                cp.log_id,
                get_trusted_authority_public_keys(),
                max_future_skew_seconds=-1,
            )
        db.close()
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()


def test_parse_checkpoint_timestamp_explicit_timezone_formats():
    # Valid explicit Z and explicit UTC offset timestamps
    dt_z = parse_checkpoint_timestamp_utc("2026-12-30T20:00:00Z")
    assert dt_z == datetime(2026, 12, 30, 20, 0, 0, tzinfo=timezone.utc)
    dt_offset = parse_checkpoint_timestamp_utc("2026-12-30T20:00:00+05:30")
    assert dt_offset == datetime(2026, 12, 30, 14, 30, 0, tzinfo=timezone.utc)
    # Historical UTC offset timestamp
    dt_hist = parse_checkpoint_timestamp_utc("2025-01-15T08:15:30+00:00")
    assert dt_hist == datetime(2025, 1, 15, 8, 15, 30, tzinfo=timezone.utc)
    # Naive and date-only timestamps must be rejected
    assert parse_checkpoint_timestamp_utc("2026-12-30T20:00:00") is None
    assert parse_checkpoint_timestamp_utc("2026-12-30") is None
    assert parse_checkpoint_timestamp_utc("") is None
    assert parse_checkpoint_timestamp_utc(None) is None
