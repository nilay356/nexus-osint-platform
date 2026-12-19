from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from ..core.deps import client_ip, get_current_user, user_agent
from ..schemas.common import AppError, ok
from ..schemas.models import InvestigationCreateIn, InvestigationPatchIn, NoteIn
from ..services import audit_service, store

router = APIRouter(prefix="/investigations", tags=["investigations"])


def _can_see(inv: dict, user: dict) -> bool:
    if user.get("role") == "admin" or inv["owner_id"] == user["id"]:
        return True
    if user["id"] in inv.get("collaborators", []) or inv.get("is_shared"):
        return True
    return False


@router.get("")
async def list_investigations(user: dict = Depends(get_current_user)):
    items = [i for i in store.investigations.values() if _can_see(i, user)]
    return ok(items, {"total": len(items)})


@router.post("")
async def create_investigation(body: InvestigationCreateIn, request: Request, user: dict = Depends(get_current_user)):
    if user.get("role") == "viewer":
        raise AppError(403, "FORBIDDEN", "Viewers cannot create investigations.")
    # Honor optional `entity_ids` passed in the raw JSON body. The typed schema
    # intentionally stays minimal (title/description/status); extra keys are
    # ignored by Pydantic, so we read them here instead of silently dropping.
    # Unknown IDs -> 404; non-list payloads -> 400. Two-step flow
    # (POST /{id}/entities) remains supported for adding entities later.
    raw: dict = {}
    try:
        parsed = await request.json()
        if isinstance(parsed, dict):
            raw = parsed
    except Exception:
        raw = {}
    entity_ids = raw.get("entity_ids", [])
    if entity_ids is None:
        entity_ids = []
    if not isinstance(entity_ids, list) or any(not isinstance(e, str) for e in entity_ids):
        raise AppError(400, "VALIDATION_ERROR", "entity_ids must be a list of entity ID strings.")
    seen: list[str] = []
    for eid in entity_ids:
        if eid in seen:
            continue
        if eid not in store.entities:
            raise AppError(404, "NOT_FOUND", f"Entity {eid} not found.")
        seen.append(eid)
    iid = store.new_id("inv")
    now = datetime.now(timezone.utc).isoformat()
    inv = {"id": iid, "title": body.title, "description": body.description, "status": body.status,
           "owner_id": user["id"], "collaborators": [], "is_shared": False,
           "entity_ids": seen, "notes": [], "created_at": now, "updated_at": now}
    store.investigations[iid] = inv
    audit_service.log(user["id"], "investigation.create", "investigation", iid, client_ip(request), user_agent(request))
    return ok(inv, {}, status=201)


@router.get("/{inv_id}")
async def get_investigation(inv_id: str, user: dict = Depends(get_current_user)):
    inv = store.investigations.get(inv_id)
    if not inv or not _can_see(inv, user):
        raise AppError(404, "NOT_FOUND", "Investigation not found.")
    return ok(inv)


@router.patch("/{inv_id}")
async def patch_investigation(inv_id: str, body: InvestigationPatchIn, request: Request,
                              user: dict = Depends(get_current_user)):
    inv = store.investigations.get(inv_id)
    if not inv or not _can_see(inv, user):
        raise AppError(404, "NOT_FOUND", "Investigation not found.")
    if inv["owner_id"] != user["id"] and user.get("role") != "admin":
        raise AppError(403, "FORBIDDEN", "Only owner/admin can update.")
    for f in ("title", "description", "status"):
        v = getattr(body, f)
        if v is not None:
            inv[f] = v
    inv["updated_at"] = datetime.now(timezone.utc).isoformat()
    audit_service.log(user["id"], "investigation.update", "investigation", inv_id, client_ip(request), user_agent(request))
    return ok(inv)


@router.delete("/{inv_id}")
async def delete_investigation(inv_id: str, request: Request, user: dict = Depends(get_current_user)):
    inv = store.investigations.get(inv_id)
    if not inv:
        raise AppError(404, "NOT_FOUND", "Investigation not found.")
    if inv["owner_id"] != user["id"] and user.get("role") != "admin":
        raise AppError(403, "FORBIDDEN", "Only owner/admin can delete.")
    del store.investigations[inv_id]
    audit_service.log(user["id"], "investigation.delete", "investigation", inv_id, client_ip(request), user_agent(request))
    return ok({"deleted": True})


@router.post("/{inv_id}/entities")
async def add_entity(inv_id: str, body: dict, request: Request, user: dict = Depends(get_current_user)):
    inv = store.investigations.get(inv_id)
    if not inv or not _can_see(inv, user):
        raise AppError(404, "NOT_FOUND", "Investigation not found.")
    eid = body.get("entity_id")
    if not eid or eid not in store.entities:
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    if eid not in inv["entity_ids"]:
        inv["entity_ids"].append(eid)
    audit_service.log(user["id"], "investigation.add_entity", "investigation", inv_id, client_ip(request), user_agent(request), {"entity_id": eid})
    return ok(inv)


@router.post("/{inv_id}/notes")
async def add_note(inv_id: str, body: NoteIn, request: Request, user: dict = Depends(get_current_user)):
    inv = store.investigations.get(inv_id)
    if not inv or not _can_see(inv, user):
        raise AppError(404, "NOT_FOUND", "Investigation not found.")
    note = {"id": store.new_id("note"), "body": body.body, "author_id": user["id"],
            "created_at": datetime.now(timezone.utc).isoformat()}
    inv["notes"].append(note)
    audit_service.log(user["id"], "investigation.add_note", "investigation", inv_id, client_ip(request), user_agent(request))
    return ok(note, {}, status=201)
