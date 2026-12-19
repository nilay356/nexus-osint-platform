"""In-memory sliding-window rate limiter (Redis token-bucket stand-in).

Production swaps the backend for Redis; the dependency signature stays the same.
"""
from __future__ import annotations

import time
from collections import defaultdict
from fastapi import Request

from ..schemas.common import AppError

_hits: dict[str, list[float]] = defaultdict(list)


def reset_limiter() -> None:
    _hits.clear()


def check_limit(key: str, limit: int, window_s: int) -> tuple[bool, int]:
    now = time.time()
    cutoff = now - window_s
    bucket = [t for t in _hits[key] if t > cutoff]
    if len(bucket) >= limit:
        retry_after = int(bucket[0] + window_s - now) + 1
        _hits[key] = bucket
        return False, max(retry_after, 1)
    bucket.append(now)
    _hits[key] = bucket
    return True, 0


def rate_limit(limit: int, window_s: int, key_prefix: str = "rl", by_user: bool = False):
    async def _dep(request: Request):
        if by_user:
            user = getattr(request.state, "user", None)
            ident = (user or {}).get("id", "anon") if isinstance(user, dict) else "anon"
        else:
            ident = request.client.host if request.client else "anon"
        key = f"{key_prefix}:{ident}:{request.url.path}"
        ok, retry_after = check_limit(key, limit, window_s)
        if not ok:
            raise AppError(429, "RATE_LIMITED", "Rate limit exceeded.", {"retry_after": retry_after})
        return True

    return _dep
