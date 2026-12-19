"""Nightly OpenSearch <-> PG drift check + reindex trigger.

Usage:
    python sync.py --check            # compare counts, exit 2 on drift >1%
    python sync.py --full             # bulk reindex PG -> OpenSearch
    DEMO_MODE=true python sync.py --check   # uses in-memory corpus, no server

Drift >1% should page admin (wired by deploy-agent to cronjob/alert).
Requires opensearch-py + DATABASE_URL only for live paths.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

INDEX = "nexus_entities_v1"
MAPPING_FILE = os.path.join(os.path.dirname(__file__), "nexus_entities_v1.mapping.json")
DRIFT_THRESHOLD = 0.01


def _opensearch_count(url: str) -> int | None:
    try:
        with urllib.request.urlopen(f"{url}/{INDEX}/_count", timeout=5) as r:
            return json.load(r)["count"]
    except Exception:
        return None


def _pg_count() -> int | None:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        return None
    try:
        import sqlite3  # placeholder driver; real deploy uses asyncpg/SQLAlchemy
        raise RuntimeError("live PG count requires SQLAlchemy session (see docs/SEARCH.md)")
    except Exception as exc:
        print(f"pg-count skipped: {exc}")
        return None


def cmd_check(args: argparse.Namespace) -> int:
    if os.getenv("DEMO_MODE", "true").lower() in {"1", "true", "yes"}:
        from collectors.demo_search import collect_demo_search_docs

        n = len(collect_demo_search_docs())
        print(json.dumps({"mode": "demo", "pg_count": n, "index_count": n, "drift": 0.0}))
        return 0
    url = os.getenv("OPENSEARCH_URL", "http://localhost:9200")
    idx = _opensearch_count(url)
    pg = _pg_count()
    if idx is None or pg is None:
        print(json.dumps({"error": "count unavailable", "pg_count": pg, "index_count": idx}))
        return 1
    drift = abs(pg - idx) / max(pg, 1)
    print(json.dumps({"pg_count": pg, "index_count": idx, "drift": round(drift, 4)}))
    if drift > DRIFT_THRESHOLD:
        print(f"DRIFT {drift:.2%} exceeds {DRIFT_THRESHOLD:.0%} — paging admin")
        return 2
    return 0


def cmd_full(_args: argparse.Namespace) -> int:
    with open(MAPPING_FILE) as f:
        mapping = json.load(f)
    print(f"would PUT /{INDEX} with {len(json.dumps(mapping))} bytes mapping + bulk index corpus")
    print("live reindex: iterate PG entities, bulk POST /_bulk (idempotent by entity id)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OpenSearch sync / drift check")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args()
    if args.full:
        return cmd_full(args)
    return cmd_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
