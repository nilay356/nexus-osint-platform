"""Investigation lifecycle + visibility isolation tests."""
import os
os.environ.setdefault("DEMO_MODE", "true")

from fastapi.testclient import TestClient

from apps.api.src.main import create_app
from apps.api.src.services import store
from apps.api.src.core.rate_limit import reset_limiter


def make_two_users():
    store.reset_demo()
    reset_limiter()
    c = TestClient(create_app())
    r1 = c.post("/api/v1/auth/register", json={"email": "owner@example.com", "password": "password123"})
    r2 = c.post("/api/v1/auth/register", json={"email": "other@example.com", "password": "password123"})
    assert r1.status_code == 201 and r2.status_code == 201
    h1 = {"Authorization": "Bearer " + r1.json()["data"]["access_token"]}
    h2 = {"Authorization": "Bearer " + r2.json()["data"]["access_token"]}
    return c, h1, h2


def test_investigation_crud():
    c, h1, _ = make_two_users()
    r = c.post("/api/v1/investigations", json={"title": "case-1"}, headers=h1)
    assert r.status_code == 201, r.text
    iid = r.json()["data"]["id"]
    r = c.get("/api/v1/investigations/" + iid, headers=h1)
    assert r.status_code == 200
    r = c.patch("/api/v1/investigations/" + iid, json={"status": "closed"}, headers=h1)
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "closed"
    r = c.delete("/api/v1/investigations/" + iid, headers=h1)
    assert r.status_code == 200
    r = c.get("/api/v1/investigations/" + iid, headers=h1)
    assert r.status_code == 404


def test_investigation_isolation_between_users():
    c, h1, h2 = make_two_users()
    r = c.post("/api/v1/investigations", json={"title": "private-case"}, headers=h1)
    iid = r.json()["data"]["id"]
    r = c.get("/api/v1/investigations/" + iid, headers=h2)
    assert r.status_code == 404  # invisible to non-member
    r = c.get("/api/v1/investigations", headers=h2)
    assert all(i["id"] != iid for i in r.json()["data"])


def test_investigation_add_entity_and_note():
    c, h1, _ = make_two_users()
    r = c.post("/api/v1/investigations", json={"title": "case-2"}, headers=h1)
    iid = r.json()["data"]["id"]
    r = c.post("/api/v1/investigations/" + iid + "/entities",
               json={"entity_id": "ent-001"}, headers=h1)
    assert r.status_code == 200, r.text
    assert "ent-001" in r.json()["data"]["entity_ids"]
    r = c.post("/api/v1/investigations/" + iid + "/entities",
               json={"entity_id": "nope"}, headers=h1)
    assert r.status_code == 404
    r = c.post("/api/v1/investigations/" + iid + "/notes",
               json={"body": "analyst note"}, headers=h1)
    assert r.status_code == 201, r.text
    assert r.json()["data"]["body"] == "analyst note"


def test_investigation_export_json_and_csv():
    c, h1, _ = make_two_users()
    r = c.post("/api/v1/investigations", json={"title": "case-3"}, headers=h1)
    iid = r.json()["data"]["id"]
    c.post("/api/v1/investigations/" + iid + "/entities", json={"entity_id": "ent-001"}, headers=h1)
    r = c.post("/api/v1/export/investigation/" + iid + "?format=json", headers=h1)
    assert r.status_code == 200, r.text
    assert "watermark" in r.json()["data"]
    r = c.post("/api/v1/export/investigation/" + iid + "?format=csv", headers=h1)
    assert r.status_code == 200
    assert "csv" in r.json()["data"]
    r = c.post("/api/v1/export/investigation/" + iid + "?format=xml", headers=h1)
    assert r.status_code == 400
