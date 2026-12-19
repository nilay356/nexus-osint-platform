from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from ..core.deps import client_ip, get_current_user, user_agent
from ..core.rate_limit import rate_limit
from ..schemas.common import AppError, ok
from ..services import audit_service, store

router = APIRouter(prefix="/export", tags=["export"])
_export_rl = Depends(rate_limit(5, 3600, key_prefix="export", by_user=True))


@router.post("/investigation/{inv_id}", dependencies=[_export_rl])
async def export_investigation(inv_id: str, request: Request, format: str = "json",
                               user: dict = Depends(get_current_user)):
    if format not in ("json", "csv"):
        raise AppError(400, "VALIDATION_ERROR", "format must be json|csv.")
    inv = store.investigations.get(inv_id)
    if not inv:
        raise AppError(404, "NOT_FOUND", "Investigation not found.")
    if inv["owner_id"] != user["id"] and user.get("role") != "admin" and user["id"] not in inv.get("collaborators", []):
        raise AppError(403, "FORBIDDEN", "Not a member of this investigation.")
    entities = [store.entities[eid] for eid in inv.get("entity_ids", []) if eid in store.entities]
    payload = {"investigation": inv, "entities": entities,
               "watermark": {"exported_by": user["id"], "exported_at": datetime.now(timezone.utc).isoformat()}}
    audit_service.log(user["id"], "export.investigation", "investigation", inv_id,
                      client_ip(request), user_agent(request), {"format": format})
    if format == "csv":
        from ..core.security import sanitize_csv_cell
        lines = ["id,type,name,risk_score"]
        for e in entities:
            lines.append(",".join(sanitize_csv_cell(e.get(k, "")) for k in ("id", "type", "name", "risk_score")))
        return ok({"csv": "\n".join(lines), "watermark": payload["watermark"]})
    return ok(payload)
