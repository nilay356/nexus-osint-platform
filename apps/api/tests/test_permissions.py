"""Permission / RBAC tests: viewer restrictions, admin-only routes, demo-guard surface."""
import os
os.environ.setdefault("DEMO_MODE", "true")

from fastapi.testclient import TestClient

from apps.api.src.main import create_app
from apps.api.src.services import store
from apps.api.src.core.rate_limit import reset_limiter
from apps.api.src.core import security as sec


def make_client(email="p@example.com", role="analyst"):
    store.reset_demo()
    reset_limiter()
    c = TestClient(create_app())
    r = c.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    uid = store.users_by_email[email]
    if role != "analyst":
        store.users[uid]["role"] = role
    tok = sec.create_access_token(uid, store.users[uid]["role"])
    return c, {"Authorization": "Bearer " + tok}


def _second_user(c, email, role="analyst"):
    r = c.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    uid = store.users_by_email[email]
    if role != "analyst":
        store.users[uid]["role"] = role
    tok = sec.create_access_token(uid, store.users[uid]["role"])
    return {"Authorization": "Bearer " + tok}


def test_viewer_cannot_create_entity_or_investigation():
    c, _ = make_client()
    hv = _second_user(c, "viewer@example.com", role="viewer")
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "v.example.com"}, headers=hv)
    assert r.status_code == 403
    r = c.post("/api/v1/investigations", json={"title": "t"}, headers=hv)
    assert r.status_code == 403
    r = c.post("/api/v1/watchlists", json={"name": "wl"}, headers=hv)
    assert r.status_code == 403


def test_viewer_can_read_but_cannot_mutate_relationship():
    c, h = make_client()
    hv = _second_user(c, "v2@example.com", role="viewer")
    r = c.get("/api/v1/entities", headers=hv)
    assert r.status_code == 200
    r = c.post("/api/v1/relationships",
               json={"source_id": "ent-001", "target_id": "ent-003", "relation_type": "RELATED_TO"},
               headers=hv)
    assert r.status_code == 403


def test_non_admin_blocked_from_audit_and_hard_delete():
    c, h = make_client()
    r = c.get("/api/v1/admin/audit-logs", headers=h)
    assert r.status_code == 403
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "hd.example.com"}, headers=h)
    eid = r.json()["data"]["id"]
    r = c.delete("/api/v1/entities/" + eid + "?hard=true", headers=h)
    assert r.status_code == 403


def test_admin_can_read_audit_and_users():
    c, _ = make_client()
    ha = _second_user(c, "admin@example.com", role="admin")
    r = c.get("/api/v1/admin/audit-logs", headers=ha)
    assert r.status_code == 200, r.text
    assert "total" in r.json()["meta"]
    r = c.get("/api/v1/admin/users", headers=ha)
    assert r.status_code == 200
    assert r.json()["meta"]["total"] >= 2


def test_register_never_grants_admin_and_watchlist_ssrf_guard():
    c, h = make_client()
    r = c.post("/api/v1/auth/register", json={"email": "new@example.com", "password": "password123"})
    assert r.json()["data"]["user"]["role"] == "analyst"  # no priv-esc
    # SSRF guard: private/loopback or plain-http webhook refused
    r = c.post("/api/v1/watchlists", json={"name": "evil", "webhook_url": "http://localhost/hook"}, headers=h)
    assert r.status_code == 400
