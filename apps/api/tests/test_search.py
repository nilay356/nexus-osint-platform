"""Search tests: envelope, pagination, suggest, advanced filters."""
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
    r = c.post("/api/v1/auth/register", json={"email": "s@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    return c, {"Authorization": "Bearer " + r.json()["data"]["access_token"]}


def test_search_envelope_and_pagination_meta():
    c, h = make_client()
    r = c.get("/api/v1/search", params={"q": "example", "page": 1, "page_size": 2}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"data", "meta", "error"}
    assert body["error"] is None
    meta = body["meta"]
    assert meta["page"] == 1 and meta["page_size"] == 2
    assert meta["total"] >= 1
    assert meta["total_pages"] >= 1
    assert len(body["data"]) <= 2


def test_search_second_page_differs():
    c, h = make_client()
    p1 = c.get("/api/v1/search", params={"q": "example", "page": 1, "page_size": 2}, headers=h).json()
    p2 = c.get("/api/v1/search", params={"q": "example", "page": 2, "page_size": 2}, headers=h).json()
    assert p1["meta"]["total"] == p2["meta"]["total"]
    ids1 = {e["id"] for e in p1["data"]}
    ids2 = {e["id"] for e in p2["data"]}
    assert ids1.isdisjoint(ids2)


def test_search_type_filter():
    c, h = make_client()
    r = c.get("/api/v1/search", params={"q": "", "type": "ip"}, headers=h)
    assert r.status_code == 200, r.text
    for e in r.json()["data"]:
        assert e["type"] == "ip"


def test_search_suggest():
    c, h = make_client()
    r = c.get("/api/v1/search/suggest", params={"q": "login"}, headers=h)
    assert r.status_code == 200, r.text
    assert isinstance(r.json()["data"], list)
    assert len(r.json()["data"]) >= 1
    r = c.get("/api/v1/search/suggest", params={"q": ""}, headers=h)
    assert r.json()["data"] == []


def test_search_advanced_min_risk_and_sort():
    c, h = make_client()
    r = c.post("/api/v1/search/advanced",
               json={"q": "", "min_risk": 80, "page": 1, "page_size": 20}, headers=h)
    assert r.status_code == 200, r.text
    for e in r.json()["data"]:
        assert (e.get("risk_score") or 0) >= 80
