from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from ..core.deps import client_ip, get_current_user, user_agent
from ..core.rate_limit import rate_limit
from ..schemas.common import AppError, ok
from ..schemas.models import WatchlistCreateIn, WatchlistItemIn
from ..services import audit_service, store

router = APIRouter(prefix="/watchlists", tags=["watchlists"])
_check_rl = Depends(rate_limit(10, 3600, key_prefix="watchcheck", by_user=True))


@router.get("")
async def list_watchlists(user: dict = Depends(get_current_user)):
    items = [w for w in store.watchlists.values() if w["user_id"] == user["id"]]
    return ok(items, {"total": len(items)})


@router.post("")
async def create_watchlist(body: WatchlistCreateIn, request: Request, user: dict = Depends(get_current_user)):
    if user.get("role") == "viewer":
        raise AppError(403, "FORBIDDEN", "Viewers cannot create watchlists.")
    from ..core.security import validate_webhook_url
    try:
        webhook = validate_webhook_url(body.webhook_url)
    except ValueError as exc:
        raise AppError(400, "VALIDATION_ERROR", f"Invalid webhook_url: {exc}")
    wid = store.new_id("wl")
    now = datetime.now(timezone.utc).isoformat()
    wl = {"id": wid, "user_id": user["id"], "name": body.name, "description": body.description,
          "cadence": body.cadence, "enabled": body.enabled, "webhook_url": webhook,
          "items": [], "created_at": now, "updated_at": now}
    store.watchlists[wid] = wl
    audit_service.log(user["id"], "watchlist.create", "watchlist", wid, client_ip(request), user_agent(request))
    return ok(wl, {}, status=201)


@router.get("/{wl_id}")
async def get_watchlist(wl_id: str, user: dict = Depends(get_current_user)):
    wl = store.watchlists.get(wl_id)
    if not wl or wl["user_id"] != user["id"]:
        raise AppError(404, "NOT_FOUND", "Watchlist not found.")
    return ok(wl)


@router.delete("/{wl_id}")
async def delete_watchlist(wl_id: str, request: Request, user: dict = Depends(get_current_user)):
    wl = store.watchlists.get(wl_id)
    if not wl or wl["user_id"] != user["id"]:
        raise AppError(404, "NOT_FOUND", "Watchlist not found.")
    del store.watchlists[wl_id]
    audit_service.log(user["id"], "watchlist.delete", "watchlist", wl_id, client_ip(request), user_agent(request))
    return ok({"deleted": True})


@router.post("/{wl_id}/items")
async def add_item(wl_id: str, body: WatchlistItemIn, request: Request, user: dict = Depends(get_current_user)):
    wl = store.watchlists.get(wl_id)
    if not wl or wl["user_id"] != user["id"]:
        raise AppError(404, "NOT_FOUND", "Watchlist not found.")
    if body.entity_id not in store.entities:
        raise AppError(404, "NOT_FOUND", "Entity not found.")
    item = {"id": store.new_id("wli"), "entity_id": body.entity_id,
            "threshold": body.threshold, "last_notified_at": None}
    wl["items"] = [i for i in wl["items"] if i["entity_id"] != body.entity_id] + [item]
    audit_service.log(user["id"], "watchlist.add_item", "watchlist", wl_id, client_ip(request), user_agent(request))
    return ok(item, {}, status=201)


@router.post("/{wl_id}/check", dependencies=[_check_rl])
async def check_watchlist(wl_id: str, request: Request, user: dict = Depends(get_current_user)):
    """Enqueue-equivalent: synchronous demo check; worker does this async in prod."""
    wl = store.watchlists.get(wl_id)
    if not wl or wl["user_id"] != user["id"]:
        raise AppError(404, "NOT_FOUND", "Watchlist not found.")
    triggered = []
    now = datetime.now(timezone.utc).isoformat()
    for item in wl["items"]:
        ent = store.entities.get(item["entity_id"])
        if ent and (ent.get("risk_score") or 0) >= (item.get("threshold") or 0):
            triggered.append(item["entity_id"])
            nid = store.new_id("notif")
            store.notifications[nid] = {"id": nid, "user_id": user["id"], "kind": "watchlist",
                                        "title": f"Watchlist hit: {ent['name']}",
                                        "body": f"Risk {ent.get('risk_score')} >= threshold {item.get('threshold')}",
                                        "ref_type": "entity", "ref_id": ent["id"],
                                        "is_read": False, "created_at": now}
            item["last_notified_at"] = now
    audit_service.log(user["id"], "watchlist.check", "watchlist", wl_id, client_ip(request), user_agent(request),
                      {"triggered": triggered})
    return ok({"job": "sync-demo", "triggered": triggered, "count": len(triggered)})
