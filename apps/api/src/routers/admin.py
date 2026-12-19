from fastapi import APIRouter, Depends, Query
from ..core.deps import require_admin
from ..schemas.common import ok
from ..services import store

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/audit-logs")
async def audit_logs(page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
                     user: dict = Depends(require_admin)):
    items = list(reversed(store.audit_logs))
    total = len(items)
    chunk = items[(page - 1) * page_size: page * page_size]
    return ok(chunk, {"page": page, "page_size": page_size, "total": total,
                      "total_pages": max((total + page_size - 1) // page_size, 1)})


@router.get("/users")
async def list_users(user: dict = Depends(require_admin)):
    items = [{"id": u["id"], "email": u["email"], "full_name": u.get("full_name"),
              "role": u.get("role"), "is_active": u.get("is_active")} for u in store.users.values()]
    return ok(items, {"total": len(items)})


@router.get("/api-keys")
async def list_all_keys(user: dict = Depends(require_admin)):
    items = [{"id": r["id"], "user_id": r["user_id"], "name": r["name"], "prefix": r["prefix"],
              "scopes": r["scopes"], "revoked": r["revoked"]} for r in store.api_keys.values()]
    return ok(items, {"total": len(items)})
