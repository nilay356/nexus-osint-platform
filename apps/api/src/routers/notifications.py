from fastapi import APIRouter, Depends
from ..core.deps import get_current_user
from ..schemas.common import AppError, ok
from ..services import store

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
async def list_notifications(user: dict = Depends(get_current_user), unread_only: bool = False):
    items = [n for n in store.notifications.values() if n["user_id"] == user["id"]]
    if unread_only:
        items = [n for n in items if not n["is_read"]]
    items.sort(key=lambda n: n["created_at"], reverse=True)
    return ok(items, {"total": len(items), "unread": sum(1 for n in items if not n["is_read"])})


@router.patch("/{notif_id}/read")
async def mark_read(notif_id: str, user: dict = Depends(get_current_user)):
    n = store.notifications.get(notif_id)
    if not n or n["user_id"] != user["id"]:
        raise AppError(404, "NOT_FOUND", "Notification not found.")
    n["is_read"] = True
    return ok(n)
