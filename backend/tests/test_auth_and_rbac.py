import os
import tempfile
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.core.database import Base, get_db
import app.main as main_module
from app.main import app
import app.api.routes.audit as audit_module
import app.api.routes.demo as demo_module
from app.models.user import AuthSession, User
from app.services.auth import (
    ROLE_AUDITOR,
    ROLE_DEPARTMENT_ADMIN,
    ROLE_ISSUING_OFFICER,
    hash_password,
    utc_now,
    verify_password,
)
from pathlib import Path
from tests.auth_helpers import create_user_and_login
from tests.conftest import attach_isolated_witness


@pytest.fixture()
def auth_env(tmp_path: Path, monkeypatch):
    fd, db_path = tempfile.mkstemp(suffix="_auth_rbac.db")
    os.close(fd)
    test_engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    monkeypatch.setattr(main_module, "engine", test_engine)
    monkeypatch.setattr(main_module, "SessionLocal", TestSession)
    monkeypatch.setattr(main_module, "seed_demo_records_if_empty", lambda _db: 0)
    monkeypatch.setattr(main_module, "seed_demo_users_if_empty", lambda _db: 0)
    cleanup_witness = attach_isolated_witness(tmp_path, monkeypatch)

    def _db_gen():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _db_gen
    with TestClient(app) as client:
        yield client, TestSession

    app.dependency_overrides.clear()
    cleanup_witness()
    test_engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


def test_password_hashing_uses_scrypt_and_salt():
    h1 = hash_password("StrongPass#2026")
    h2 = hash_password("StrongPass#2026")
    assert h1.startswith("scrypt$")
    assert h1 != h2  # unique random salt
    assert verify_password("StrongPass#2026", h1) is True
    assert verify_password("WrongPass", h1) is False


def test_login_logout_and_invalid_credentials(auth_env):
    client, TestSession = auth_env
    hdrs = create_user_and_login(
        client, TestSession, "officer.rev", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
    )

    # /auth/me works with Bearer token
    me = client.get("/api/v1/auth/me", headers=hdrs)
    assert me.status_code == 200
    assert me.json()["username"] == "officer.rev"

    # Bad password -> 401
    bad = client.post("/api/v1/auth/login", json={"username": "officer.rev", "password": "wrong-password"})
    assert bad.status_code == 401

    # Logout revokes session -> subsequent /auth/me returns 401
    assert client.post("/api/v1/auth/logout", headers=hdrs).status_code == 200
    assert client.get("/api/v1/auth/me", headers=hdrs).status_code == 401


def test_expired_session_rejected(auth_env):
    client, TestSession = auth_env
    hdrs = create_user_and_login(
        client, TestSession, "officer.exp", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
    )
    db = TestSession()
    sess = db.query(AuthSession).first()
    sess.expires_at = utc_now() - timedelta(minutes=5)
    db.commit()
    db.close()

    assert client.get("/api/v1/auth/me", headers=hdrs).status_code == 401


def test_unauthenticated_privileged_endpoints_rejected(auth_env):
    client, _ = auth_env
    # Clear cookies on client
    client.cookies.clear()

    assert client.post("/api/v1/records", json={
        "title": "Unauth", "department": "State Revenue & Land Records",
        "category": "Land Record", "issued_by": "X", "summary": "Should fail."
    }).status_code == 401
    assert client.post("/api/v1/checkpoints/sync").status_code == 401
    assert client.post("/api/v1/checkpoints/retry").status_code == 401
    assert client.post("/api/v1/demo/reset", json={"confirm": "RESET_DEMO_DATA"}).status_code == 401
    assert client.get("/api/v1/users").status_code == 401


def test_rbac_permission_boundaries_and_cross_tenant_denial(auth_env):
    client, TestSession = auth_env
    rev_officer = create_user_and_login(
        client, TestSession, "off.rev", "State Revenue & Land Records", ROLE_ISSUING_OFFICER
    )
    edu_officer = create_user_and_login(
        client, TestSession, "off.edu", "Ministry of Education", ROLE_ISSUING_OFFICER
    )
    rev_admin = create_user_and_login(
        client, TestSession, "adm.rev", "State Revenue & Land Records", ROLE_DEPARTMENT_ADMIN
    )
    auditor = create_user_and_login(
        client, TestSession, "aud.1", "Independent Audit Cell", ROLE_AUDITOR
    )

    # Revenue officer issues in own department -> 201
    r = client.post(
        "/api/v1/records",
        headers=rev_officer,
        json={
            "title": "Synthetic Land Extract",
            "department": "State Revenue & Land Records",
            "category": "Land Record",
            "issued_by": "Taluka Office",
            "summary": "Own department issuance.",
        },
    )
    assert r.status_code == 201
    rec_num = r.json()["record_number"]

    # Cross-tenant issuance denied -> 403
    assert client.post(
        "/api/v1/records",
        headers=rev_officer,
        json={
            "title": "Cross Tenant",
            "department": "Ministry of Education",
            "category": "Certificate",
            "issued_by": "Taluka Office",
            "summary": "Should be denied.",
        },
    ).status_code == 403

    # Cross-tenant amendment denied -> 403
    assert client.post(
        "/api/v1/records",
        headers=edu_officer,
        json={
            "title": "Cross Tenant Amend",
            "department": "Ministry of Education",
            "category": "Land Record",
            "issued_by": "Edu Officer",
            "summary": "Should be denied.",
            "record_action": "AMENDED",
            "parent_record_number": rec_num,
        },
    ).status_code == 403

    # Cross-tenant protected record read denied -> 403
    assert client.get(
        "/api/v1/records/department/protected?department=Ministry of Education",
        headers=rev_officer,
    ).status_code == 403

    # Auditor & Admin cannot issue records -> 403
    for non_issuer in (auditor, rev_admin):
        assert client.post(
            "/api/v1/records",
            headers=non_issuer,
            json={
                "title": "Role Violation",
                "department": "State Revenue & Land Records",
                "category": "Land Record",
                "issued_by": "X",
                "summary": "Should fail.",
            },
        ).status_code == 403

    # Issuing officer cannot sync checkpoints, manage users, or reset demo -> 403
    assert client.post("/api/v1/checkpoints/sync", headers=rev_officer).status_code == 403
    assert client.get("/api/v1/users", headers=rev_officer).status_code == 403
    assert client.post("/api/v1/demo/reset", headers=rev_officer, json={"confirm": "RESET_DEMO_DATA"}).status_code == 403

    # Auditor cannot manage users or reset demo -> 403
    assert client.get("/api/v1/users", headers=auditor).status_code == 403
    assert client.post("/api/v1/demo/reset", headers=auditor, json={"confirm": "RESET_DEMO_DATA"}).status_code == 403

    # Public citizen verification still works without auth
    client.cookies.clear()
    v = client.post("/api/v1/verify", json={"record_number": rec_num})
    assert v.status_code == 200
    assert v.json()["verified"] is True


def test_department_admin_user_management_tenant_isolation(auth_env):
    client, TestSession = auth_env
    rev_admin = create_user_and_login(
        client, TestSession, "adm.rev2", "State Revenue & Land Records", ROLE_DEPARTMENT_ADMIN
    )
    edu_admin = create_user_and_login(
        client, TestSession, "adm.edu2", "Ministry of Education", ROLE_DEPARTMENT_ADMIN
    )

    # Create user in own department -> 201
    created = client.post(
        "/api/v1/users",
        headers=rev_admin,
        json={
            "username": "new.rev.officer",
            "full_name": "New Revenue Officer",
            "department": "State Revenue & Land Records",
            "role": "ISSUING_OFFICER",
            "password": "StrongPassword#1",
        },
    )
    assert created.status_code == 201
    new_id = created.json()["id"]

    # Create user in another department -> 403
    assert client.post(
        "/api/v1/users",
        headers=rev_admin,
        json={
            "username": "cross.edu.officer",
            "full_name": "Cross Edu Officer",
            "department": "Ministry of Education",
            "role": "ISSUING_OFFICER",
            "password": "StrongPassword#1",
        },
    ).status_code == 403

    # Another department's admin cannot modify rev_admin's user -> 403
    assert client.patch(
        f"/api/v1/users/{new_id}",
        headers=edu_admin,
        json={"is_active": False},
    ).status_code == 403


def test_demo_reset_still_blocked_in_production_even_for_admin(auth_env, monkeypatch):
    client, TestSession = auth_env
    rev_admin = create_user_and_login(
        client, TestSession, "adm.prod", "State Revenue & Land Records", ROLE_DEPARTMENT_ADMIN
    )
    monkeypatch.setattr(demo_module, "get_settings", lambda: Settings(APP_ENV="production"))
    assert client.post(
        "/api/v1/demo/reset", headers=rev_admin, json={"confirm": "RESET_DEMO_DATA"}
    ).status_code == 403
