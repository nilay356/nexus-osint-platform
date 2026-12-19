"""Celery beat schedule (demo-safe; plain dict, no broker import needed)."""
from __future__ import annotations

BEAT_SCHEDULE = {
    "collectors-hourly-demo-refresh": {
        "task": "apps.api.src.workers.tasks.collect_all_task",
        "schedule": 3600.0,
        "options": {"queue": "collect"},
    },
    "opensearch-nightly-reindex": {
        "task": "apps.api.src.workers.tasks.reindex_stub",
        "schedule": 86400.0,
        "options": {"queue": "index"},
    },
}
