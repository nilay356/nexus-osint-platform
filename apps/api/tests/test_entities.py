"""Entity CRUD + observations tests."""
import os
os.environ.setdefault("DEMO_MODE", "true")

from fastapi.testclient import TestClient

from apps.api.src.main import create_app
from apps.api.src.services import store
from apps.api.src.core.rate_limit import reset_limiter
from apps.api.src.core import security as sec


def make_client(role="analyst"):
    store.reset_demo()
    reset_limiter()
    c = TestClient(create_app())
    r = c.post("/api/v1/auth/register", json={"email": "e@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    if role != "analyst":
        uid = store.users_by_email["e@example.com"]
        store.users[uid]["role"] = role
        tok = sec.create_access_token(uid, role)
    else:
        tok = r.json()["data"]["access_token"]
    return c, {"Authorization": "Bearer " + tok}


def test_entity_crud_roundtrip():
    c, h = make_client()
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "test.example.com"}, headers=h)
    assert r.status_code == 201, r.text
    eid = r.json()["data"]["id"]
    r = c.get("/api/v1/entities/" + eid, headers=h)
    assert r.status_code == 200
    r = c.patch("/api/v1/entities/" + eid, json={"description": "updated"}, headers=h)
    assert r.status_code == 200
    assert r.json()["data"]["description"] == "updated"
    r = c.delete("/api/v1/entities/" + eid, headers=h)
    assert r.status_code == 200
    r = c.get("/api/v1/entities/" + eid, headers=h)
    assert r.status_code == 404


def test_entity_soft_delete_vs_hard_delete_admin_only():
    c, h = make_client()
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "soft.example.com"}, headers=h)
    eid = r.json()["data"]["id"]
    r = c.delete("/api/v1/entities/" + eid + "?hard=true", headers=h)
    assert r.status_code == 403  # analyst cannot hard-delete
    r = c.delete("/api/v1/entities/" + eid, headers=h)
    assert r.json()["data"] == {"deleted": True, "hard": False}

    ca, ha = make_client(role="admin")
    r = ca.post("/api/v1/entities", json={"type": "domain", "name": "hard.example.com"}, headers=ha)
    eid2 = r.json()["data"]["id"]
    r = ca.delete("/api/v1/entities/" + eid2 + "?hard=true", headers=ha)
    assert r.status_code == 200
    assert r.json()["data"]["hard"] is True


def test_entity_requires_auth_and_404():
    c, _ = make_client()
    r = c.get("/api/v1/entities")
    assert r.status_code == 401
    _, h = make_client()
    # NOTE: make_client resets store; re-create client state via second call is fresh.
    c2 = TestClient(create_app())
    r = c2.get("/api/v1/entities/no-such-id", headers=h)
    assert r.status_code == 404


def test_observation_create_and_invalid_source():
    c, h = make_client()
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "obs.example.com"}, headers=h)
    eid = r.json()["data"]["id"]
    r = c.post("/api/v1/entities/" + eid + "/observations",
               json={"source_id": "src-dns", "content": "demo observation", "confidence": 70}, headers=h)
    assert r.status_code == 201, r.text
    r = c.post("/api/v1/entities/" + eid + "/observations",
               json={"source_id": "nope", "content": "x", "confidence": 50}, headers=h)
    assert r.status_code == 400
    r = c.get("/api/v1/entities/" + eid + "/observations", headers=h)
    assert r.status_code == 200
    assert r.json()["meta"]["total"] == 1


def test_entities_list_pagination_envelope():
    c, h = make_client()
    r = c.get("/api/v1/entities", params={"page": 1, "page_size": 5}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"data", "meta", "error"}
    assert body["meta"]["page_size"] == 5
    assert body["meta"]["total"] >= 12  # demo seed
