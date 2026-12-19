"""Demo search collector shim — pure synthetic data, zero DB/network imports.

Used by search_service in-memory fallback and by seed scripts.
All fixtures are RFC5737 / example.* ONLY (demo-guard safe).
"""

from __future__ import annotations

import os
import sys

# Allow `from apps.api.src.services import search_service` + direct import.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

try:
    from apps.api.src.services.search_service import (
        DemoEntity,
        build_demo_corpus,
        get_demo_corpus,
        normalize,
    )
except ImportError:  # fallback when imported as top-level `collectors` package
    from services.search_service import (  # type: ignore
        DemoEntity,
        build_demo_corpus,
        get_demo_corpus,
        normalize,
    )


def collect_demo_search_docs() -> list[dict]:
    """Return OpenSearch-ready docs for the demo corpus (for seed/sync)."""
    return [e.to_doc() for e in build_demo_corpus()]


def collect_demo_entities() -> list[dict]:
    """Return plain entity dicts (for PG seed scripts)."""
    docs = []
    for e in get_demo_corpus():
        docs.append(
            {
                "id": e.id,
                "type": e.type,
                "name": e.name,
                "normalized_name": normalize(e.name),
                "description": e.description,
                "tags": list(e.tags),
                "risk_score": e.risk_score,
                "meta": dict(e.meta),
            }
        )
    return docs


__all__ = [
    "DemoEntity",
    "build_demo_corpus",
    "collect_demo_entities",
    "collect_demo_search_docs",
    "get_demo_corpus",
    "normalize",
]
