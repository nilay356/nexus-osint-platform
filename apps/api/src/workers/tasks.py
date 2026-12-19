"""Collector worker tasks (demo-safe; broker-agnostic).

In production these are celery tasks (Redis broker). Here they are plain
functions with the same names/signatures so `collect_task.delay(...)` can be
swapped in without changing call sites.
"""
from __future__ import annotations

import os

os.environ.setdefault("DEMO_MODE", "true")


def collect_task(adapter: str, targets: list[str] | None = None) -> dict:
    """Run one adapter's pipeline; returns JSON-serializable result."""
    from apps.api.src.collectors import REGISTRY, run_pipeline

    if adapter not in REGISTRY:
        return {"adapter": adapter, "error": f"unknown adapter: {adapter}"}
    col = REGISTRY[adapter]()
    res = run_pipeline(col, targets or ["login.example.com"])
    return {"adapter": adapter, "observations": res.observations,
            "sources": res.sources, "errors": res.errors}


def collect_all_task(targets: list[str] | None = None) -> dict:
    """Run every demo adapter; returns merged pipeline JSON."""
    from apps.api.src.collectors import run_all_demo

    return run_all_demo(targets=targets)


def reindex_stub() -> dict:
    """Nightly OpenSearch reindex placeholder (compares counts, no-op in demo)."""
    return {"job": "reindex --full", "mode": "demo", "status": "noop",
            "note": "demo store is source of truth; drift check skipped"}
