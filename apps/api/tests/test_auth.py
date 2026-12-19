"""Auth tests: register/login/refresh/logout/me, lockout, validation."""
import os
os.environ.setdefault("DEMO_MODE", "true")

from fastapi.testclient import TestClient

from apps.api.src.main import create_app
from apps.api.src.services import store
from apps.api.src.core.rate_limit import reset_limiter


def make_client():
    store.reset_demo()
    reset_limiter()
    return TestClient(create_app())


def test_register_envelope_and_defaults_analyst():
    c = make_client()
    r = c.post("/api/v1/auth/register", json={"email": "analyst@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert set(body) == {"data", "meta", "error"}
    assert body["error"] is None
    assert body["data"]["user"]["role"] == "analyst"
    assert body["data"]["token_type"] == "bearer"


def test_register_duplicate_rejected():
    c = make_client()
    c.post("/api/v1/auth/register", json={"email": "dup@example.com", "password": "password123"})
    r = c.post("/api/v1/auth/register", json={"email": "dup@example.com", "password": "password123"})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_register_invalid_email_and_short_password():
    c = make_client()
    r = c.post("/api/v1/auth/register", json={"email": "not-an-email", "password": "password123"})
    assert r.status_code == 400
    r = c.post("/api/v1/auth/register", json={"email": "ok@example.com", "password": "short"})
    assert r.status_code == 422  # pydantic min_length


def test_login_ok_and_wrong_password():
    c = make_client()
    c.post("/api/v1/auth/register", json={"email": "u@example.com", "password": "password123"})
    r = c.post("/api/v1/auth/login", json={"email": "u@example.com", "password": "password123"})
    assert r.status_code == 200, r.text
    assert "access_token" in r.json()["data"]
    r = c.post("/api/v1/auth/login", json={"email": "u@example.com", "password": "wrongpass1"})
    assert r.status_code == 401


def test_login_lockout_after_5_fails():
    c = make_client()
    c.post("/api/v1/auth/register", json={"email": "lock@example.com", "password": "password123"})
    for _ in range(5):
        c.post("/api/v1/auth/login", json={"email": "lock@example.com", "password": "wrongpass1"})
    r = c.post("/api/v1/auth/login", json={"email": "lock@example.com", "password": "wrongpass1"})
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "RATE_LIMITED"


def test_refresh_rotation_single_use_and_logout():
    c = make_client()
    r = c.post("/api/v1/auth/register", json={"email": "r@example.com", "password": "password123"})
    refresh = r.json()["data"]["refresh_token"]
    r1 = c.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r1.status_code == 200, r1.text
    new_refresh = r1.json()["data"]["refresh_token"]
    r2 = c.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r2.status_code == 401  # old token revoked after rotation
    r3 = c.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert r3.status_code == 200
    r4 = c.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert r4.status_code == 401


def test_me_requires_auth_and_returns_user():
    c = make_client()
    r = c.get("/api/v1/auth/me")
    assert r.status_code == 401
    r = c.post("/api/v1/auth/register", json={"email": "me@example.com", "password": "password123"})
    h = {"Authorization": "Bearer " + r.json()["data"]["access_token"]}
    r = c.get("/api/v1/auth/me", headers=h)
    assert r.status_code == 200
    assert r.json()["data"]["email"] == "me@example.com"
