"""Search over in-memory entities (OpenSearch in production)."""
from __future__ import annotations

from . import store


def _all_entities():
    return [e for e in store.entities.values() if not e.get("deleted_at")]


def search(q: str = "", type_: str = "", tags: list | None = None,
           min_risk: int | None = None, sort: str = "") -> list[dict]:
    items = _all_entities()
    if type_:
        items = [e for e in items if e["type"] == type_]
    if tags:
        items = [e for e in items if any(t in e.get("tags", []) for t in tags)]
    if min_risk is not None:
        items = [e for e in items if (e.get("risk_score") or 0) >= min_risk]
    if q:
        ql = q.lower()
        scored = []
        for e in items:
            hay = f"{e['name']} {e.get('description','')} {' '.join(e.get('tags',[]))}".lower()
            if ql in hay:
                boost = 3 if ql in e["name"].lower() else 1
                scored.append((boost, e))
        scored.sort(key=lambda t: (-t[0], -(t[1].get("risk_score") or 0)))
        items = [e for _, e in scored]
    elif sort == "risk_score":
        items = sorted(items, key=lambda e: -(e.get("risk_score") or 0))
    elif sort == "name":
        items = sorted(items, key=lambda e: e["name"].lower())
    return items


def suggest(q: str, limit: int = 8) -> list[dict]:
    if not q:
        return []
    ql = q.lower()
    out = [e for e in _all_entities() if e["name"].lower().startswith(ql)]
    out += [e for e in _all_entities() if ql in e["name"].lower() and e not in out]
    return [{"id": e["id"], "name": e["name"], "type": e["type"]} for e in out[:limit]]
