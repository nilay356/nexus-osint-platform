"""Graph traversal with depth cap + cycle guard."""
from __future__ import annotations

from ..schemas.common import AppError
from . import store

MAX_DEPTH = 3
MAX_EDGES = 200
MAX_NODES = 200

# Canonical NEXUS graph vocabulary (uppercase in spec, lowercase in store).
NODE_TYPES: tuple[str, ...] = (
    "email",
    "username",
    "domain",
    "ip",
    "url",
    "organization",
    "source",
)

EDGE_TYPES: tuple[str, ...] = (
    "FOUND_ON",
    "MENTIONED_BY",
    "RESOLVES_TO",
    "HOSTED_ON",
    "RELATED_TO",
)

# Legacy demo-corpus values accepted for backward compatibility (never written
# for new edges; normalized on read). Forbidden to change models/, so the
# graph layer owns this mapping.
_LEGACY_NODE_MAP: dict[str, str] = {
    "person": "username",
    "social": "username",
    "breach": "email",
    "certificate": "url",
    "other": "source",
}

_LEGACY_EDGE_MAP: dict[str, str] = {
    "points_to": "RESOLVES_TO",
    "affiliated": "RELATED_TO",
    "related": "RELATED_TO",
    "owns": "HOSTED_ON",
    "hosts": "HOSTED_ON",
    "mentions": "MENTIONED_BY",
    "found_on": "FOUND_ON",
    "mentioned_by": "MENTIONED_BY",
    "resolves_to": "RESOLVES_TO",
    "hosted_on": "HOSTED_ON",
    "related_to": "RELATED_TO",
}


def normalize_node_type(raw: str | None) -> str:
    key = (raw or "").strip().lower()
    if key in NODE_TYPES:
        return key
    if key in _LEGACY_NODE_MAP:
        return _LEGACY_NODE_MAP[key]
    raise AppError(400, "VALIDATION_ERROR", f"Unknown node type '{raw}'. Expected one of: {', '.join(sorted(set(NODE_TYPES)))}.")


def normalize_edge_type(raw: str | None) -> str:
    key = (raw or "").strip()
    if key in EDGE_TYPES:
        return key
    lowered = key.lower()
    if lowered in _LEGACY_EDGE_MAP:
        return _LEGACY_EDGE_MAP[lowered]
    upper = key.upper()
    if upper in EDGE_TYPES:
        return upper
    raise AppError(400, "VALIDATION_ERROR", f"Unknown edge type '{raw}'. Expected one of: {', '.join(EDGE_TYPES)}.")


def _present_node(entity: dict) -> dict:
    """Return a copy with a canonical `node_type` field (original `type` kept)."""
    node = dict(entity)
    try:
        node["node_type"] = normalize_node_type(entity.get("type"))
    except AppError:
        node["node_type"] = entity.get("type")
    return node


def _present_edge(rel: dict) -> dict:
    edge = dict(rel)
    raw = rel.get("relation_type")
    try:
        edge["relation_type"] = normalize_edge_type(raw)
    except AppError:
        pass
    return edge


def get_graph(entity_id: str, depth: int = 2) -> dict:
    if entity_id not in store.entities or store.entities[entity_id].get("deleted_at"):
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    if depth < 1 or depth > MAX_DEPTH:
        raise AppError(400, "VALIDATION_ERROR", f"depth must be 1..{MAX_DEPTH}.")
    adj: dict[str, list[dict]] = {}
    for r in store.relationships.values():
        adj.setdefault(r["source_id"], []).append(r)
        adj.setdefault(r["target_id"], []).append(r)
    seen_nodes: set[str] = {entity_id}
    seen_edge_ids: set[str] = set()
    frontier = [entity_id]
    nodes = [_present_node(store.entities[entity_id])]
    edges: list[dict] = []
    truncated = False
    for _ in range(depth):
        nxt: list[str] = []
        for nid in frontier:
            for r in adj.get(nid, []):
                if r["id"] in seen_edge_ids:
                    continue  # cycle / diamond guard: emit each edge once
                if len(edges) >= MAX_EDGES or len(nodes) >= MAX_NODES:
                    truncated = True
                    break
                seen_edge_ids.add(r["id"])
                edges.append(_present_edge(r))
                other = r["target_id"] if r["source_id"] == nid else r["source_id"]
                # Cycle guard: never revisit a node already in the traversal.
                if other not in seen_nodes and other in store.entities:
                    if store.entities[other].get("deleted_at"):
                        continue
                    seen_nodes.add(other)
                    nodes.append(_present_node(store.entities[other]))
                    nxt.append(other)
            if truncated:
                break
        frontier = nxt
        if not frontier or truncated:
            break
    return {
        "nodes": nodes,
        "edges": edges[:MAX_EDGES],
        "meta": {
            "root_id": entity_id,
            "depth": depth,
            "max_depth": MAX_DEPTH,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "max_edges": MAX_EDGES,
            "truncated": truncated,
            "node_types": list(NODE_TYPES),
            "edge_types": list(EDGE_TYPES),
        },
    }


def get_timeline(entity_id: str, limit: int = 50) -> dict:
    """Chronological observations (+ relationship events) for an entity."""
    if entity_id not in store.entities or store.entities[entity_id].get("deleted_at"):
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    limit = max(1, min(limit, 200))
    obs = [o for o in store.observations.values() if o.get("entity_id") == entity_id]
    obs.sort(key=lambda o: (o.get("observed_at") or o.get("created_at") or ""))
    rel_events = [r for r in store.relationships.values()
                  if r.get("source_id") == entity_id or r.get("target_id") == entity_id]
    rel_events.sort(key=lambda r: (r.get("created_at") or ""))
    items: list[dict] = [{"kind": "observation", **o} for o in obs[:limit]]
    return {
        "entity": _present_node(store.entities[entity_id]),
        "items": items,
        "related_edge_count": len(rel_events),
        "meta": {"limit": limit, "observation_count": len(obs)},
    }
