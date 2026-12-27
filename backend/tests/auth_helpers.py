from sqlalchemy.orm import Session

from app.models.user import User
from app.services.auth import hash_password


def create_user_and_login(
    client,
    SessionLocal,
    username: str,
    department: str,
    role: str,
    password: str = "TestPass#2026",
) -> dict:
    """Create a synthetic test user in an isolated DB and return Authorization headers."""
    db: Session = SessionLocal()
    existing = db.query(User).filter(User.username == username).first()
    if not existing:
        db.add(
            User(
                username=username,
                full_name=f"Test {username}",
                department=department,
                role=role,
                password_hash=hash_password(password),
                is_active=True,
            )
        )
        db.commit()
    db.close()

    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
