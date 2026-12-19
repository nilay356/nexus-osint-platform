"""API-side collector shims (no routers/models touched).

Thin re-exports of the standalone `collectors/` package plus a demo-safe
`run_all_demo()` helper with injected in-memory sinks. Zero DB imports at
module load (ARCHITECTURE.md S9).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))

from collectors.base import (  # noqa: F401,E402
    Collector, DemoGuardError, LiveFetchRefused, Normalizer, Observation,
    Provenance, RateLimiter, RateLimitedError, Source, Validator,
    run_pipeline, to_opensearch_doc,
)
from collectors.run import REGISTRY, build_all, run  # noqa: F401,E402


def run_all_demo(targets: list[str] | None = None,
                 adapters: list[str] | None = None) -> dict:
    """Run all demo collectors with in-memory sinks; returns pipeline JSON."""
    os.environ.setdefault("DEMO_MODE", "true")
    db, oss, srcs = [], [], []
    out = run(targets=targets, adapters=adapters, db_sink=db.append,
              os_sink=oss.append, source_sink=srcs.append)
    out["sinks"] = {"db_docs": len(db), "opensearch_docs": len(oss), "sources": len(srcs)}
    return out


__all__ = ["Collector", "DemoGuardError", "LiveFetchRefused", "Normalizer",
           "Observation", "Provenance", "RateLimiter", "RateLimitedError",
           "Source", "Validator", "REGISTRY", "build_all", "run",
           "run_all_demo", "run_pipeline", "to_opensearch_doc"]
