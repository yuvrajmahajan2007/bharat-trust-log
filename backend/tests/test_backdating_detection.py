from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.models.checkpoint import SignedCheckpoint
from app.models.record import GovernmentRecord
from app.services.auth import ROLE_ISSUING_OFFICER
from app.services.checkpoint import issue_signed_checkpoint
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
        cp = SignedCheckpoint(
            log_id="tz-test",
            checkpoint_seq=1,
            tree_size=1,
            merkle_root=db_rec.merkle_root_at_issue,
            timestamp="2026-12-30T20:00:00+00:00",
            checkpoint_hash="a" * 64,
            signature_hex="b" * 128,
            public_key_hex="c" * 64,
            signing_key_id="auth-ed25519-v1",
        )
        _, status_utc, days_utc, _ = evaluate_backdating_discrepancy(db_rec, [cp], "UTC", 0)
        _, status_ist, days_ist, _ = evaluate_backdating_discrepancy(db_rec, [cp], "Asia/Kolkata", 0)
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
