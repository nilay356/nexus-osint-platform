"""Auth router: register/login/refresh/logout/me + API keys."""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request

from ..core import security as sec
from ..core.deps import client_ip, get_current_user, user_agent
from ..core.rate_limit import rate_limit
from ..schemas.common import AppError, ok
from ..schemas.models import ApiKeyCreateIn, LoginIn, RefreshIn, RegisterIn
from ..services import audit_service, store

router = APIRouter(prefix="/auth", tags=["auth"])
_auth_rl = Depends(rate_limit(10, 60, key_prefix="auth"))


def _public_user(u: dict) -> dict:
    return {"id": u["id"], "email": u["email"], "full_name": u.get("full_name"),
            "role": u.get("role", "analyst"), "is_active": u.get("is_active", True),
            "created_at": u.get("created_at")}


@router.post("/register", dependencies=[_auth_rl])
async def register(body: RegisterIn, request: Request):
    try:
        email = sec.validate_email(body.email)
    except ValueError:
        raise AppError(400, "VALIDATION_ERROR", "Invalid email address.")
    if email in store.users_by_email:
        raise AppError(400, "VALIDATION_ERROR", "Email already registered.")
    uid = f"user-{uuid.uuid4().hex[:8]}"
    # SECURITY FIX: never auto-grant admin to the first registrant (priv-esc).
    # Bootstrap admins only via seeded env / out-of-band promotion.
    role = "analyst"
    user = {"id": uid, "email": email, "password_hash": sec.hash_password(body.password),
            "full_name": body.full_name, "role": role, "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()}
    store.users[uid] = user
    store.users_by_email[email] = uid
    audit_service.log(uid, "auth.register", "user", uid, client_ip(request), user_agent(request))
    access = sec.create_access_token(uid, role)
    raw, digest = sec.new_refresh_token()
    store.sessions[digest] = {"user_id": uid, "expires_at": time.time() + 7 * 86400, "revoked": False}
    return ok({"user": _public_user(user), "access_token": access, "refresh_token": raw,
               "token_type": "bearer"}, {}, status=201)


@router.post("/login", dependencies=[_auth_rl])
async def login(body: LoginIn, request: Request):
    try:
        email = sec.validate_email(body.email)
    except ValueError:
        raise AppError(400, "VALIDATION_ERROR", "Invalid email address.")
    key = f"{client_ip(request)}:{email}"
    attempts = store.failed_logins.setdefault(key, [])
    if sec.is_locked(attempts):
        raise AppError(429, "RATE_LIMITED", "Too many failed attempts. Try again later.")
    uid = store.users_by_email.get(email)
    user = store.users.get(uid or "")
    if not user or not sec.verify_password(body.password, user["password_hash"]):
        attempts.append(time.time())
        raise AppError(401, "FORBIDDEN", "Invalid credentials.")
    if not user.get("is_active"):
        raise AppError(403, "FORBIDDEN", "Account disabled.")
    store.failed_logins[key] = []
    audit_service.log(user["id"], "auth.login", "user", user["id"], client_ip(request), user_agent(request))
    access = sec.create_access_token(user["id"], user.get("role", "analyst"))
    raw, digest = sec.new_refresh_token()
    store.sessions[digest] = {"user_id": user["id"], "expires_at": time.time() + 7 * 86400, "revoked": False}
    return ok({"user": _public_user(user), "access_token": access, "refresh_token": raw, "token_type": "bearer"})


@router.post("/refresh", dependencies=[_auth_rl])
async def refresh(body: RefreshIn, request: Request):
    digest = sec.hash_token(body.refresh_token)
    sess = store.sessions.get(digest)
    if not sess or sess.get("revoked") or sess["expires_at"] < time.time():
        raise AppError(401, "FORBIDDEN", "Invalid refresh token.")
    sess["revoked"] = True  # rotation
    user = store.users.get(sess["user_id"])
    if not user:
        raise AppError(401, "FORBIDDEN", "User not found.")
    access = sec.create_access_token(user["id"], user.get("role", "analyst"))
    raw, new_digest = sec.new_refresh_token()
    store.sessions[new_digest] = {"user_id": user["id"], "expires_at": time.time() + 7 * 86400, "revoked": False}
    return ok({"access_token": access, "refresh_token": raw, "token_type": "bearer"})


@router.post("/logout", dependencies=[_auth_rl])
async def logout(body: RefreshIn, request: Request):
    digest = sec.hash_token(body.refresh_token)
    sess = store.sessions.get(digest)
    if sess:
        sess["revoked"] = True
    return ok({"revoked": True})


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return ok(_public_user(user))


@router.post("/api-keys")
async def create_api_key(body: ApiKeyCreateIn, user: dict = Depends(get_current_user), request: Request = None):
    full, key_hash, prefix = sec.new_api_key()
    kid = f"key-{uuid.uuid4().hex[:8]}"
    expires_at = (datetime.now(timezone.utc) + timedelta(days=body.expires_in_days)).isoformat() if body.expires_in_days else None
    store.api_keys[key_hash] = {"id": kid, "user_id": user["id"], "name": body.name,
                                "key_hash": key_hash, "prefix": prefix, "scopes": body.scopes,
                                "expires_at": expires_at, "revoked": False,
                                "created_at": datetime.now(timezone.utc).isoformat()}
    audit_service.log(user["id"], "auth.apikey.create", "api_key", kid)
    return ok({"api_key": full, "prefix": prefix, "id": kid, "scopes": body.scopes}, {}, status=201)


@router.get("/api-keys")
async def list_api_keys(user: dict = Depends(get_current_user)):
    items = [{"id": r["id"], "name": r["name"], "prefix": r["prefix"], "scopes": r["scopes"],
              "revoked": r["revoked"], "created_at": r["created_at"]}
             for r in store.api_keys.values() if r["user_id"] == user["id"]]
    return ok(items, {"total": len(items)})


@router.delete("/api-keys/{key_id}")
async def revoke_api_key(key_id: str, user: dict = Depends(get_current_user)):
    for rec in store.api_keys.values():
        if rec["id"] == key_id and rec["user_id"] == user["id"]:
            rec["revoked"] = True
            audit_service.log(user["id"], "auth.apikey.revoke", "api_key", key_id)
            return ok({"revoked": True})
    raise AppError(404, "NOT_FOUND", "API key not found.")
