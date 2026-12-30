from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.models.record import MonitorAlert
from app.services.auth import ROLE_AUDITOR, ROLE_DEPARTMENT_ADMIN, ROLE_ISSUING_OFFICER
from app.services.monitor import run_monitor_cycle
from scripts.tamper_demo import run_tamper, validate_safe_database_url
from tests.auth_helpers import create_user_and_login
from tests.conftest import attach_isolated_witness


def test_tamper_script_refuses_remote_neon_and_allows_safe_hosts():
    validate_safe_database_url("sqlite:///./bharat_trust_log.db")
    validate_safe_database_url("postgresql+psycopg2://u:p@localhost:5432/btl")
    validate_safe_database_url("postgresql+psycopg2://u:p@127.0.0.1:5432/btl")
    validate_safe_database_url("postgresql+psycopg2://u:p@postgres:5432/btl")

    with pytest.raises(ValueError, match="Refusing to run"):
        validate_safe_database_url(
            "postgresql+psycopg2://neondb_owner:secret@ep-plain-sun.us-east-2.aws.neon.tech/btl_authority"
        )
    with pytest.raises(ValueError, match="host"):
        validate_safe_database_url("postgresql://u:p@localhost/db?host=example.neon.tech")
    with pytest.raises(ValueError, match="hostaddr"):
        validate_safe_database_url("postgresql://u:p@localhost/db?hostaddr=1.2.3.4")


def test_tamper_script_edit_and_delete_and_monitor_dedup_and_rbac(tmp_path: Path, monkeypatch, capsys):
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)
    db_file = tmp_path / "monitor_demo.db"
    db_url = f"sqlite:///{db_file}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        off_hdrs = create_user_and_login(
            client, SessionLocal, "mon_off", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
        )
        aud_hdrs = create_user_and_login(
            client, SessionLocal, "mon_aud", "State Revenue & Land Records", ROLE_AUDITOR
        )
        adm_hdrs = create_user_and_login(
            client, SessionLocal, "mon_adm", "State Revenue & Land Records", ROLE_DEPARTMENT_ADMIN
        )

        r1 = client.post(
            "/api/v1/records",
            headers=off_hdrs,
            json={
                "title": "Monitor Test Record 1",
                "department": "State Revenue & Land Records",
                "category": "Land Extract",
                "issued_by": "Collector",
                "summary": "Clean original summary 1",
            },
        )
        r2 = client.post(
            "/api/v1/records",
            headers=off_hdrs,
            json={
                "title": "Monitor Test Record 2",
                "department": "State Revenue & Land Records",
                "category": "Land Extract",
                "issued_by": "Collector",
                "summary": "Clean original summary 2",
            },
        )
        assert r1.status_code == 201 and r2.status_code == 201
        rec1 = r1.json()["record_number"]
        rec2 = r2.json()["record_number"]

        # Unreachable witness must NOT produce a tampering alert
        with SessionLocal() as db:
            created_unreachable = run_monitor_cycle(db, fetch_witness_fn=lambda *_a, **_kw: None)
            assert created_unreachable == []
            assert db.query(MonitorAlert).count() == 0

        # Tamper record 1 via tamper_demo.py --mode edit
        rc_edit = run_tamper(rec1, mode="edit", database_url=db_url, edited_summary="TAMPERED VIA SCRIPT")
        assert rc_edit == 0
        out_edit = capsys.readouterr().out
        assert "=== BEFORE ===" in out_edit and "=== AFTER (EDIT) ===" in out_edit

        # First monitor cycle detects HASH_TAMPERING_DETECTED; second cycle does NOT duplicate it
        with SessionLocal() as db:
            first_alerts = run_monitor_cycle(db, fetch_witness_fn=lambda *_a, **_kw: None)
            assert any(a.alert_type == "HASH_TAMPERING_DETECTED" and a.affected_target == rec1 for a in first_alerts)
            second_alerts = run_monitor_cycle(db, fetch_witness_fn=lambda *_a, **_kw: None)
            assert second_alerts == []
            assert (
                db.query(MonitorAlert)
                .filter(MonitorAlert.alert_type == "HASH_TAMPERING_DETECTED", MonitorAlert.affected_target == rec1)
                .count()
                == 1
            )

        # Delete record 2 via tamper_demo.py --mode delete & check witness rollback alert
        rc_del = run_tamper(rec2, mode="delete", database_url=db_url)
        assert rc_del == 0
        out_del = capsys.readouterr().out
        assert "=== AFTER (DELETE) ===" in out_del

        import app.api.routes.audit as audit_mod
        with SessionLocal() as db:
            rb_alerts = run_monitor_cycle(db, fetch_witness_fn=audit_mod._fetch_witness_status)
            assert any(a.alert_type == "ROLLBACK_DETECTED" for a in rb_alerts)

        # RBAC on GET /api/v1/monitor/alerts
        client.cookies.clear()
        assert client.get("/api/v1/monitor/alerts").status_code == 401
        assert client.get("/api/v1/monitor/alerts", headers=off_hdrs).status_code == 403
        aud_resp = client.get("/api/v1/monitor/alerts", headers=aud_hdrs)
        adm_resp = client.get("/api/v1/monitor/alerts", headers=adm_hdrs)
        assert aud_resp.status_code == 200 and adm_resp.status_code == 200
        alert_types = {a["alert_type"] for a in aud_resp.json()}
        assert "HASH_TAMPERING_DETECTED" in alert_types
        assert "ROLLBACK_DETECTED" in alert_types
    finally:
        app.dependency_overrides.clear()
        cleanup_witness()
        engine.dispose()
