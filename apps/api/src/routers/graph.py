from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from ..core.deps import client_ip, get_current_user, user_agent
from ..schemas.common import AppError, ok
from ..schemas.models import RelationshipCreateIn
from ..services import audit_service, graph_service, store

router = APIRouter(tags=["graph"])


@router.get("/entities/{entity_id}/graph")
async def entity_graph(entity_id: str, depth: int = 2, user: dict = Depends(get_current_user)):
    return ok(**_envelope(graph_service.get_graph(entity_id, depth)))


@router.get("/entities/{entity_id}/timeline")
async def entity_timeline(entity_id: str, limit: int = 50, user: dict = Depends(get_current_user)):
    return ok(**_envelope(graph_service.get_timeline(entity_id, limit)))


def _envelope(payload: dict) -> dict:
    meta = payload.pop("meta", {}) if isinstance(payload, dict) else {}
    return {"data": payload, "meta": meta}


@router.post("/relationships")
async def create_relationship(body: RelationshipCreateIn, request: Request, user: dict = Depends(get_current_user)):
    if user.get("role") == "viewer":
        raise AppError(403, "FORBIDDEN", "Viewers cannot create relationships.")
    if body.source_id == body.target_id:
        raise AppError(400, "VALIDATION_ERROR", "source_id and target_id must differ.")
    for eid in (body.source_id, body.target_id):
        if eid not in store.entities:
            raise AppError(404, "NOT_FOUND", f"Entity {eid} not found.")
    relation_type = graph_service.normalize_edge_type(body.relation_type)
    for r in store.relationships.values():
        try:
            existing = graph_service.normalize_edge_type(r.get("relation_type"))
        except AppError:
            existing = r.get("relation_type")
        if (r["source_id"], r["target_id"]) == (body.source_id, body.target_id) and existing == relation_type:
            raise AppError(400, "VALIDATION_ERROR", "Relationship already exists.")
    rid = store.new_id("rel")
    rel = {"id": rid, "source_id": body.source_id, "target_id": body.target_id,
           "relation_type": relation_type, "strength": body.strength,
           "evidence": body.evidence, "created_by": user["id"],
           "created_at": datetime.now(timezone.utc).isoformat()}
    store.relationships[rid] = rel
    audit_service.log(user["id"], "relationship.create", "relationship", rid, client_ip(request), user_agent(request))
    return ok(rel, {}, status=201)


@router.delete("/relationships/{rel_id}")
async def delete_relationship(rel_id: str, request: Request, user: dict = Depends(get_current_user)):
    if rel_id not in store.relationships:
        raise AppError(404, "NOT_FOUND", "Relationship not found.")
    del store.relationships[rel_id]
    audit_service.log(user["id"], "relationship.delete", "relationship", rel_id, client_ip(request), user_agent(request))
    return ok({"deleted": True})
