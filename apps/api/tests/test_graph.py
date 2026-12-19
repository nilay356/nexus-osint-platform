"""Graph + timeline tests: depth cap, cycle guard, validation."""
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
    r = c.post("/api/v1/auth/register", json={"email": "g@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    return c, {"Authorization": "Bearer " + r.json()["data"]["access_token"]}


def test_graph_depth_cap_enforced():
    c, h = make_client()
    for bad in (0, 4, 99):
        r = c.get("/api/v1/entities/ent-001/graph", params={"depth": bad}, headers=h)
        assert r.status_code == 400, (bad, r.text)
        assert "depth" in r.json()["error"]["message"]


def test_graph_returns_nodes_edges_and_meta():
    c, h = make_client()
    r = c.get("/api/v1/entities/ent-001/graph", params={"depth": 2}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"data", "meta", "error"}
    assert "nodes" in body["data"] and "edges" in body["data"]
    assert body["meta"]["root_id"] == "ent-001"
    assert body["meta"]["max_depth"] == 3
    assert body["meta"]["node_count"] >= 1


def test_graph_missing_entity_404_and_requires_auth():
    c, h = make_client()
    r = c.get("/api/v1/entities/nope/graph", headers=h)
    assert r.status_code == 404
    r = c.get("/api/v1/entities/ent-001/graph")
    assert r.status_code == 401


def test_relationship_create_duplicate_and_self_rejected():
    c, h = make_client()
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "ga.example.com"}, headers=h)
    a = r.json()["data"]["id"]
    r = c.post("/api/v1/entities", json={"type": "domain", "name": "gb.example.com"}, headers=h)
    b = r.json()["data"]["id"]
    r = c.post("/api/v1/relationships",
               json={"source_id": a, "target_id": b, "relation_type": "RELATED_TO"}, headers=h)
    assert r.status_code == 201, r.text
    r = c.post("/api/v1/relationships",
               json={"source_id": a, "target_id": b, "relation_type": "RELATED_TO"}, headers=h)
    assert r.status_code == 400
    r = c.post("/api/v1/relationships",
               json={"source_id": a, "target_id": a, "relation_type": "RELATED_TO"}, headers=h)
    assert r.status_code == 400
    r = c.post("/api/v1/relationships",
               json={"source_id": a, "target_id": b, "relation_type": "BOGUS"}, headers=h)
    assert r.status_code == 400


def test_timeline_returns_observations():
    c, h = make_client()
    r = c.get("/api/v1/entities/ent-001/timeline", headers=h)
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert "items" in data and "entity" in data
    assert len(data["items"]) >= 1
    assert all(i["kind"] == "observation" for i in data["items"])
