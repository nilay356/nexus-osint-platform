from fastapi import APIRouter, Depends, Query, Request
from ..core.deps import get_current_user, get_optional_user
from ..core.rate_limit import rate_limit
from ..schemas.common import AppError, ok, paginate
from ..schemas.models import AdvancedSearchIn
from ..services import audit_service, search_service
from ..services import store as store_mod

router = APIRouter(prefix="/search", tags=["search"])
_search_rl = Depends(rate_limit(60, 60, key_prefix="search"))


def _page(items: list, page: int, page_size: int):
    total = len(items)
    start = (page - 1) * page_size
    return items[start:start + page_size], paginate(items, total, page, page_size)


@router.get("", dependencies=[_search_rl])
async def search(q: str = Query(default=""), type: str = Query(default=""),
                 page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
                 sort: str = Query(default=""), request: Request = None,
                 user: dict | None = Depends(get_optional_user)):
    items = search_service.search(q=q, type_=type, sort=sort)
    chunk, meta = _page(items, page, page_size)
    if user:
        store_mod.saved_searches.append({"user_id": user["id"], "query": q, "filters": {"type": type}})
    audit_service.log(user["id"] if user else None, "search.create", "search", "",
                      request.client.host if request and request.client else "", "")
    return ok(chunk, meta)


@router.get("/suggest", dependencies=[_search_rl])
async def suggest(q: str = Query(default=""), user: dict | None = Depends(get_optional_user)):
    return ok(search_service.suggest(q))


@router.post("/advanced", dependencies=[_search_rl])
async def advanced(body: AdvancedSearchIn, request: Request,
                   user: dict | None = Depends(get_optional_user)):
    items = search_service.search(q=body.q or "", type_=body.type or "",
                                  tags=body.tags, min_risk=body.min_risk, sort=body.sort or "")
    chunk, meta = _page(items, body.page, body.page_size)
    return ok(chunk, meta)
