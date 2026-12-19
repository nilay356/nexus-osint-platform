"""Audit hook: every mutating action + login + export must call log()."""
from __future__ import annotations

from typing import Any, Optional
from . import store


def log(actor_id: Optional[str], action: str, resource_type: str = "", resource_id: str = "",
        ip: str = "", user_agent: str = "", diff: Any = None) -> dict:
    entry = {
        "id": len(store.audit_logs) + 1,
        "actor_id": actor_id,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "ip": ip,
        "user_agent": user_agent,
        "diff": diff or {},
    }
    from datetime import datetime, timezone
    entry["created_at"] = datetime.now(timezone.utc).isoformat()
    store.audit_logs.append(entry)
    return entry
