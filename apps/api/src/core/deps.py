"""AuthN/AuthZ dependencies. Supports Bearer JWT or X-API-Key."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..schemas.common import AppError
from ..core import security as sec
from ..services import store

_bearer = HTTPBearer(auto_error=False)

# Try to import DB-agent models read-only (do not create/overwrite them).
try:  # pragma: no cover - optional
    import importlib
    _models = importlib.import_module("apps.api.src.models")
except Exception:
    _models = None


def get_db():
    """Return DB session or None when DEMO_MODE / no DATABASE_URL (in-memory fallback)."""
    from ..core.config import settings
    if settings.use_demo_store:
        return None
    return None  # Postgres wiring lands here when DATABASE_URL is set (DB agent owns models/).


async def _resolve_user(request: Request) -> dict | None:
    api_key = request.headers.get("X-API-Key")
    if api_key:
        for rec in store.api_keys.values():
            if not rec.get("revoked") and sec.verify_api_key(api_key, rec["key_hash"]):
                exp = rec.get("expires_at")
                if exp:
                    try:
                        if datetime.fromisoformat(exp) < datetime.now(timezone.utc):
                            raise AppError(401, "FORBIDDEN", "API key expired.")
                    except AppError:
                        raise
                    except Exception:
                        raise AppError(401, "FORBIDDEN", "Invalid API key.")
                user = store.users.get(rec["user_id"])
                if user and user.get("is_active"):
                    request.state.api_scopes = rec.get("scopes", ["read"])
                    return user
                raise AppError(401, "FORBIDDEN", "User not found or inactive.")
        raise AppError(401, "FORBIDDEN", "Invalid API key.")
    auth: HTTPAuthorizationCredentials | None = await _bearer(request)
    if auth and auth.credentials:
        try:
            payload = sec.decode_access_token(auth.credentials)
        except Exception:
            raise AppError(401, "FORBIDDEN", "Invalid or expired token.")
        user = store.users.get(payload.get("sub", ""))
        if not user or not user.get("is_active"):
            raise AppError(401, "FORBIDDEN", "User not found or inactive.")
        return user
    return None


async def get_current_user(request: Request) -> dict:
    user = await _resolve_user(request)
    if not user:
        raise AppError(401, "FORBIDDEN", "Authentication required.")
    request.state.user = {"id": user["id"], "role": user.get("role")}
    return user


async def get_optional_user(request: Request) -> dict | None:
    user = await _resolve_user(request)
    if user:
        request.state.user = {"id": user["id"], "role": user.get("role")}
    else:
        request.state.user = {"id": "anon", "role": "viewer"}
    return user


def require_roles(*roles: str):
    async def _dep(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in roles:
            raise AppError(403, "FORBIDDEN", "Insufficient role.")
        return user

    return _dep


require_admin = require_roles("admin")


def require_scopes(*scopes: str):
    """Enforce API-key scopes. JWT users (no scopes set) pass; API-key users must hold each scope."""
    async def _dep(request: Request, user: dict = Depends(get_current_user)) -> dict:
        required = set(scopes)
        key_scopes = getattr(request.state, "api_scopes", None)
        if key_scopes is None:
            return user  # JWT session — role checks apply instead
        if not required.issubset(set(key_scopes or [])):
            raise AppError(403, "FORBIDDEN", "API key lacks required scope.")
        return user

    return _dep


require_write_scope = require_scopes("write")


def client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def user_agent(request: Request) -> str:
    return request.headers.get("user-agent", "")
