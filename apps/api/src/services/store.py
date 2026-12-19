"""Mutable in-memory store seeded from demo corpus. Postgres replaces this layer."""
from __future__ import annotations

import copy
import time
import uuid
from datetime import datetime, timezone

from ..core.demo import DEMO_ENTITIES, DEMO_OBSERVATIONS, DEMO_RELATIONSHIPS, DEMO_SOURCES

users: dict[str, dict] = {}
users_by_email: dict[str, str] = {}
sessions: dict[str, dict] = {}  # refresh_hash -> {user_id, expires_at, revoked}
api_keys: dict[str, dict] = {}  # key_hash -> record
failed_logins: dict[str, list[float]] = {}
entities: dict[str, dict] = {}
observations: dict[str, dict] = {}
relationships: dict[str, dict] = {}
investigations: dict[str, dict] = {}
notes: dict[str, dict] = {}
watchlists: dict[str, dict] = {}
watchlist_items: dict[str, dict] = {}
notifications: dict[str, dict] = {}
audit_logs: list[dict] = []
saved_searches: list[dict] = []


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def reset_demo() -> None:
    users.clear(); users_by_email.clear(); sessions.clear(); api_keys.clear()
    failed_logins.clear(); entities.clear(); observations.clear(); relationships.clear()
    investigations.clear(); notes.clear(); watchlists.clear(); watchlist_items.clear()
    notifications.clear(); audit_logs.clear(); saved_searches.clear()
    for s in DEMO_SOURCES:
        pass  # sources are static seed, served via list_sources()
    for e in DEMO_ENTITIES:
        entities[e["id"]] = {**copy.deepcopy(e), "normalized_name": e["name"].lower(),
                             "created_at": _now(), "updated_at": _now(), "deleted_at": None}
    for o in DEMO_OBSERVATIONS:
        observations[o["id"]] = {**copy.deepcopy(o), "observed_at": _now(), "created_at": _now()}
    for r in DEMO_RELATIONSHIPS:
        relationships[r["id"]] = {**copy.deepcopy(r), "created_at": _now()}


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


reset_demo()
