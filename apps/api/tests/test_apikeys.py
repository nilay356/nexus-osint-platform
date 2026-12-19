"""API-key lifecycle + header auth tests."""
import os
os.environ.setdefault("DEMO_MODE", "true")

from fastapi.testclient import TestClient

from apps.api.src.main import create_app
from apps.api.src.services import store
from apps.api.src.core.rate_limit import reset_limiter


def make_client():
    store.reset_demo()
    reset_limiter()
    c = TestClient(create_app())
    r = c.post("/api/v1/auth/register", json={"email": "k@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    return c, {"Authorization": "Bearer " + r.json()["data"]["access_token"]}


def test_api_key_create_and_list():
    c, h = make_client()
    r = c.post("/api/v1/auth/api-keys", json={"name": "ci", "scopes": ["read"]}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()["data"]
    assert body["api_key"].startswith("nex_")
    assert "prefix" in body and "id" in body
    r = c.get("/api/v1/auth/api-keys", headers=h)
    assert r.status_code == 200
    assert r.json()["meta"]["total"] == 1


def test_api_key_authenticates_via_header():
    c, h = make_client()
    r = c.post("/api/v1/auth/api-keys", json={"name": "ci", "scopes": ["read"]}, headers=h)
    key = r.json()["data"]["api_key"]
    r = c.get("/api/v1/entities", headers={"X-API-Key": key})
    assert r.status_code == 200, r.text


def test_api_key_revoke_blocks_further_use():
    c, h = make_client()
    r = c.post("/api/v1/auth/api-keys", json={"name": "ci", "scopes": ["read"]}, headers=h)
    kid = r.json()["data"]["id"]
    key = r.json()["data"]["api_key"]
    r = c.delete("/api/v1/auth/api-keys/" + kid, headers=h)
    assert r.status_code == 200
    r = c.get("/api/v1/entities", headers={"X-API-Key": key})
    assert r.status_code == 401


def test_api_key_invalid_rejected_and_requires_auth():
    c, _ = make_client()
    r = c.get("/api/v1/entities", headers={"X-API-Key": "nex_bogus_invalid"})
    assert r.status_code == 401
    r = c.post("/api/v1/auth/api-keys", json={"name": "x"})
    assert r.status_code == 401
