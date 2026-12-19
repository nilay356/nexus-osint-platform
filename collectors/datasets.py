"""User-dataset adapter — user-supplied rows (CSV/dict) normalized to observations.

Lawful by construction: the analyst uploads data they already have rights to.
The adapter NEVER fetches anything; it validates, normalizes, redacts PII
(non-demo emails redacted, SSNs rejected) and attaches provenance recording
the uploader + filename. Demo mode additionally enforces the demo-guard
(example.com / TEST-NET ranges only).
"""
from __future__ import annotations

from .base import Collector, Observation


class DatasetCollector(Collector):
    name = "dataset"
    kind = "dataset"
    reliability = 60
    calls_per_min = 100
    source_id = "src-dataset"

    DEMO_ROWS = [
        {"entity": "login.example.com", "note": "User report: lookalike login page (demo).", "confidence": 60},
        {"entity": "192.0.2.10", "note": "Firewall log hit from demo sensor.", "confidence": 70},
        {"entity": "Example Holdings Ltd", "note": "Analyst note: synthetic org of interest.", "confidence": 50},
    ]

    def __init__(self, rows: list[dict] | None = None, filename: str = "demo-upload.csv",
                 uploaded_by: str = "demo-analyst", **kw) -> None:
        super().__init__(**kw)
        self.rows = rows if rows is not None else list(self.DEMO_ROWS)
        self.filename = filename
        self.uploaded_by = uploaded_by

    def demo_collect(self, target: str) -> tuple[object, list[Observation]]:
        src = self.source_for("", "Demo User Dataset", None, 60)
        src.meta.update({"filename": self.filename, "uploaded_by": self.uploaded_by})
        obs = [Observation(entity_ref=str(r.get("entity", target or "login.example.com")),
                           source_id=src.id,
                           confidence=int(r.get("confidence", 60)),
                           content=str(r.get("note", "")),
                           meta={"filename": self.filename, "uploaded_by": self.uploaded_by})
               for r in self.rows]
        return src, obs

    # Live mode == same path: user data, no network. Guard still applies per-row
    # via Validator (demo-guard only active when DEMO_MODE=true).
    def live_collect(self, target: str):
        src = self.source_for("upload", "User Dataset Upload", None, 55)
        src.meta.update({"filename": self.filename, "uploaded_by": self.uploaded_by})
        obs = [Observation(entity_ref=str(r.get("entity", target)),
                           source_id=src.id,
                           confidence=int(r.get("confidence", 50)),
                           content=str(r.get("note", "")),
                           meta={"filename": self.filename, "uploaded_by": self.uploaded_by})
               for r in self.rows]
        return src, obs
