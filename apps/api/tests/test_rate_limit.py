"""Rate-limit tests: search 60/min -> 429, auth 10/min -> 429."""
import os
os.environ.setdefault("DEMO_MODE", "true")

from fastapi.testclient import TestClient

from apps.api.src.main import create_app
from apps.api.src.services import store
from apps.api.src.core.rate_limit import reset_limiter


def test_search_rate_limit_429_with_envelope():
    store.reset_demo()
    reset_limiter()
    c = TestClient(create_app())
    r = c.post("/api/v1/auth/register", json={"email": "rl@example.com", "password": "password123"})
    h = {"Authorization": "Bearer " + r.json()["data"]["access_token"]}
    statuses = set()
    last_429 = None
    for _ in range(65):
        r = c.get("/api/v1/search", params={"q": "demo"}, headers=h)
        statuses.add(r.status_code)
        if r.status_code == 429:
            last_429 = r
    assert 429 in statuses
    body = last_429.json()
    assert set(body) == {"data", "meta", "error"}
    assert body["error"]["code"] == "RATE_LIMITED"


def test_auth_rate_limit_429():
    store.reset_demo()
    reset_limiter()
    c = TestClient(create_app())
    statuses = set()
    for i in range(12):
        r = c.post("/api/v1/auth/register",
                   json={"email": "flood%d@example.com" % i, "password": "password123"})
        statuses.add(r.status_code)
    assert 429 in statuses
