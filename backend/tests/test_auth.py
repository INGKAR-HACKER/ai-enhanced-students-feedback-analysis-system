from sqlalchemy import select
from app.models.entities import User, AuthSession, Role
from app.core.security import verify_password
from conftest import csrf

ACCOUNT = {"name": "Test Student", "email": "student@example.edu", "password": "TestPassword!2026"}


def test_registration_persistence_role_and_password(client, db):
    response = client.post("/api/auth/register", json=ACCOUNT)
    assert response.status_code == 201
    assert response.json()["role"] == "student"
    user = db.scalar(select(User).where(User.email == ACCOUNT["email"]))
    assert user.password_hash != ACCOUNT["password"]
    assert verify_password(ACCOUNT["password"], user.password_hash)
    assert "httponly" in response.headers.get_list("set-cookie")[0].lower()
    assert client.get("/api/auth/me").json()["id"] == user.id
    assert client.post("/api/auth/register", json=ACCOUNT).status_code == 409


def test_no_public_privileged_registration(client):
    assert client.post("/api/auth/register", json={**ACCOUNT, "role": "admin"}).status_code == 422
    assert client.get("/api/auth/me").status_code == 401


def test_csrf_logout_revocation_and_login(client, db):
    client.post("/api/auth/register", json=ACCOUNT)
    token = client.cookies.get("campus_session")
    assert client.post("/api/auth/logout").status_code == 403
    assert client.post("/api/auth/logout", headers=csrf(client)).status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    client.cookies.set("campus_session", token)
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": ACCOUNT["email"], "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": ACCOUNT["email"], "password": ACCOUNT["password"]}).status_code == 200


def test_origin_and_validation(client):
    assert client.post("/api/auth/register", json=ACCOUNT, headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/auth/register", json={**ACCOUNT, "password": "short"}).status_code == 422


def test_profile_and_password_revoke_all_sessions(client):
    client.post("/api/auth/register", json=ACCOUNT)
    assert client.put("/api/auth/profile", headers=csrf(client), json={"name": "Updated Student", "bio": "Bio", "language": "kk", "theme": "dark"}).json()["theme"] == "dark"
    assert client.post("/api/auth/password", headers=csrf(client), json={"current_password": ACCOUNT["password"], "new_password": "AnotherPassword!2026"}).status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_email_reset_unconfigured_and_bad_token(client):
    assert client.post("/api/auth/forgot-password", json={"email": ACCOUNT["email"]}).status_code == 503
    assert client.post("/api/auth/reset-password", json={"token": "x"*48, "password": ACCOUNT["password"]}).status_code == 400
