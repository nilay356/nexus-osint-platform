"""NEXUS FastAPI app factory. DEMO_MODE=true -> fully in-memory."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .core.config import settings
from .routers import admin, auth, entities, export, graph, health, investigations, notifications, search, watchlists
from .schemas.common import AppError


def create_app() -> FastAPI:
    app = FastAPI(title="NEXUS OSINT API", version="1.0.0",
                  docs_url="/docs", openapi_url="/openapi.json")

    origins = ["*"] if settings.CORS_ORIGINS == "*" else [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
    # SECURITY: wildcard origin must never be combined with credentials
    # (browsers reject it; it also leaks Bearer tokens cross-origin).
    allow_credentials = False if origins == ["*"] else True
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=allow_credentials,
                       allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                       allow_headers=["Authorization", "Content-Type", "X-API-Key"],
                       max_age=600)

    @app.middleware("http")
    async def guards(request: Request, call_next):
        if request.method in ("POST", "PUT", "PATCH"):
            clen = request.headers.get("content-length")
            try:
                if clen and int(clen) > settings.MAX_BODY_BYTES:
                    return JSONResponse(status_code=413, content={"data": None, "meta": {},
                        "error": {"code": "VALIDATION_ERROR", "message": "Body too large.", "details": None}})
            except (ValueError, TypeError):
                return JSONResponse(status_code=400, content={"data": None, "meta": {},
                    "error": {"code": "VALIDATION_ERROR", "message": "Invalid Content-Length.", "details": None}})
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        if request.url.scheme == "https":
            resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status,
                            content={"data": None, "meta": {},
                                     "error": {"code": exc.code, "message": exc.message, "details": exc.details}})

    # K8s probes (no auth, no prefix)
    app.include_router(health.router)
    prefix = "/api/v1"
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(search.router, prefix=prefix)
    app.include_router(entities.router, prefix=prefix)
    app.include_router(graph.router, prefix=prefix)
    app.include_router(investigations.router, prefix=prefix)
    app.include_router(watchlists.router, prefix=prefix)
    app.include_router(notifications.router, prefix=prefix)
    app.include_router(export.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix)
    return app


app = create_app()
