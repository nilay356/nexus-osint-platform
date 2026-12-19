"""Entities CRUD + nested observations."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Request

from ..core.deps import client_ip, get_current_user, user_agent
from ..schemas.common import AppError, ok, paginate
from ..schemas.models import EntityCreateIn, EntityPatchIn, ObservationCreateIn
from ..core.demo import DEMO_SOURCES
from ..services import audit_service, search_service, store

router = APIRouter(prefix="/entities", tags=["entities"])


def _visible():
    return [e for e in store.entities.values() if not e.get("deleted_at")]


@router.get("")
async def list_entities(type: str = Query(default=""), q: str = Query(default=""),
                        page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
                        user: dict = Depends(get_current_user)):
    items = search_service.search(q=q, type_=type)
    total = len(items)
    chunk = items[(page - 1) * page_size: page * page_size]
    return ok(chunk, paginate(items, total, page, page_size))


@router.get("/{entity_id}")
async def get_entity(entity_id: str, user: dict = Depends(get_current_user)):
    ent = store.entities.get(entity_id)
    if not ent or ent.get("deleted_at"):
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    return ok(ent)


@router.post("")
async def create_entity(body: EntityCreateIn, request: Request, user: dict = Depends(get_current_user)):
    if user.get("role") == "viewer":
        raise AppError(403, "FORBIDDEN", "Viewers cannot create entities.")
    eid = store.new_id("ent")
    now = datetime.now(timezone.utc).isoformat()
    ent = {"id": eid, "type": body.type, "name": body.name, "normalized_name": body.name.lower(),
           "description": body.description, "risk_score": body.risk_score, "tags": body.tags,
           "meta": body.meta, "created_by": user["id"], "created_at": now, "updated_at": now, "deleted_at": None}
    store.entities[eid] = ent
    audit_service.log(user["id"], "entity.create", "entity", eid, client_ip(request), user_agent(request), {"name": body.name})
    return ok(ent, {}, status=201)


@router.patch("/{entity_id}")
async def patch_entity(entity_id: str, body: EntityPatchIn, request: Request, user: dict = Depends(get_current_user)):
    if user.get("role") == "viewer":
        raise AppError(403, "FORBIDDEN", "Viewers cannot update entities.")
    ent = store.entities.get(entity_id)
    if not ent or ent.get("deleted_at"):
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    diff = {}
    for f in ("name", "description", "risk_score", "tags", "meta"):
        v = getattr(body, f)
        if v is not None:
            diff[f] = {"old": ent.get(f), "new": v}
            ent[f] = v
    if "name" in diff:
        ent["normalized_name"] = ent["name"].lower()
    ent["updated_at"] = datetime.now(timezone.utc).isoformat()
    audit_service.log(user["id"], "entity.update", "entity", entity_id, client_ip(request), user_agent(request), diff)
    return ok(ent)


@router.delete("/{entity_id}")
async def delete_entity(entity_id: str, request: Request, hard: bool = False, user: dict = Depends(get_current_user)):
    ent = store.entities.get(entity_id)
    if not ent or ent.get("deleted_at"):
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    if hard and user.get("role") != "admin":
        raise AppError(403, "FORBIDDEN", "Only admins can hard-delete.")
    if hard:
        del store.entities[entity_id]
    else:
        ent["deleted_at"] = datetime.now(timezone.utc).isoformat()
    audit_service.log(user["id"], "entity.delete", "entity", entity_id, client_ip(request), user_agent(request), {"hard": hard})
    return ok({"deleted": True, "hard": hard})


@router.get("/{entity_id}/observations")
async def list_observations(entity_id: str, user: dict = Depends(get_current_user)):
    if entity_id not in store.entities:
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    items = [o for o in store.observations.values() if o["entity_id"] == entity_id]
    return ok(items, {"total": len(items)})


@router.post("/{entity_id}/observations")
async def add_observation(entity_id: str, body: ObservationCreateIn, request: Request,
                          user: dict = Depends(get_current_user)):
    if user.get("role") == "viewer":
        raise AppError(403, "FORBIDDEN", "Viewers cannot add observations.")
    if entity_id not in store.entities:
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    if body.source_id not in {s["id"] for s in DEMO_SOURCES}:
        raise AppError(400, "VALIDATION_ERROR", "observation must reference a valid source_id.")
    oid = store.new_id("obs")
    now = datetime.now(timezone.utc).isoformat()
    obs = {"id": oid, "entity_id": entity_id, "source_id": body.source_id, "content": body.content,
           "confidence": body.confidence, "meta": body.meta, "observed_at": now,
           "created_by": user["id"], "created_at": now}
    store.observations[oid] = obs
    audit_service.log(user["id"], "observation.create", "observation", oid, client_ip(request), user_agent(request))
    return ok(obs, {}, status=201)
