"""Smoke tests for NEXUS API in DEMO_MODE (in-memory, no DB)."""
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


def auth_headers(client):
    r = client.post("/api/v1/auth/register", json={"email": "analyst@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    token = r.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_healthz():
    c = make_client()
    r = c.get("/healthz")
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "ok"


def test_search_demo():
    c = make_client()
    h = auth_headers(c)
    r = c.get("/api/v1/search", params={"q": "example"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "data" in body and "meta" in body
    assert body["meta"]["total"] >= 1


def test_auth_flow_and_audit():
    c = make_client()
    h = auth_headers(c)
    r = c.get("/api/v1/auth/me", headers=h)
    assert r.status_code == 200
    # SECURITY: register no longer auto-grants admin (priv-esc fix).
    # Simulate out-of-band bootstrap promotion for this test.
    uid = store.users_by_email["analyst@example.com"]
    store.users[uid]["role"] = "admin"
    from apps.api.src.core import security as sec
    admin_token = sec.create_access_token(uid, "admin")
    h = {"Authorization": f"Bearer {admin_token}"}
    # create entity -> audit hook
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "new.example.com"}, headers=h)
    assert r.status_code == 201, r.text
    # bootstrapped admin can read audit logs
    r = c.get("/api/v1/admin/audit-logs", headers=h)
    assert r.status_code == 200, r.text
    actions = [e["action"] for e in r.json()["data"]]
    assert "entity.create" in actions


def test_rate_limit_search():
    c = make_client()
    h = auth_headers(c)
    statuses = set()
    for _ in range(65):
        r = c.get("/api/v1/search", params={"q": "demo"}, headers=h)
        statuses.add(r.status_code)
    assert 429 in statuses
