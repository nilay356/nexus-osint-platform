from fastapi import APIRouter
from ..schemas.common import ok

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def healthz():
    return ok({"status": "ok", "service": "nexus-api"}, {"version": "1.0.0"})


@router.get("/readyz")
async def readyz():
    from ..core.config import settings
    mode = "demo" if settings.use_demo_store else "postgres"
    return ok({"status": "ready", "store": mode}, {})
