"""Collector registry + CLI entrypoint.

Usage:
    python -m collectors run [--target login.example.com] [--adapter dns]
    python collectors/run.py [same args]
"""
from __future__ import annotations

from .base import Collector, run_pipeline
from .cert import CertCollector
from .datasets import DatasetCollector
from .dns import DnsCollector
from .github import GithubCollector
from .web import WebCollector

REGISTRY: dict[str, type[Collector]] = {
    "dns": DnsCollector,
    "cert": CertCollector,
    "github": GithubCollector,
    "web": WebCollector,
    "dataset": DatasetCollector,
}

DEFAULT_TARGETS: dict[str, list[str]] = {
    "dns": ["login.example.com", "192.0.2.10"],
    "cert": ["login.example.com"],
    "github": ["example-osint"],
    "web": ["https://www.example.com/research"],
    "dataset": ["dataset-upload"],
}


def build_all() -> list[Collector]:
    return [DnsCollector(), CertCollector(), GithubCollector(), WebCollector(), DatasetCollector()]


def run(targets: list[str] | None = None, adapters: list[str] | None = None,
        db_sink=None, os_sink=None, source_sink=None) -> dict:
    wanted = adapters or sorted(REGISTRY)
    out: dict = {"collectors": {}, "observations": [], "sources": [], "errors": []}
    for name in wanted:
        if name not in REGISTRY:
            out["errors"].append(f"unknown adapter: {name}")
            continue
        col = REGISTRY[name]()
        # Explicit user targets go to every adapter; otherwise each adapter
        # gets its own fixture target (avoids URLs leaking into repo names).
        slice_targets = targets or DEFAULT_TARGETS[name]
        if name == "dataset":
            slice_targets = ["dataset-upload"]
        res = run_pipeline(col, slice_targets, db_sink=db_sink, os_sink=os_sink,
                           source_sink=source_sink)
        out["collectors"][name] = {"observations": len(res.observations),
                                   "sources": len(res.sources), "errors": res.errors}
        out["observations"].extend(res.observations)
        out["sources"].extend(res.sources)
        out["errors"].extend(res.errors)
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse, json, os
    os.environ.setdefault("DEMO_MODE", "true")
    ap = argparse.ArgumentParser(prog="collectors", description="NEXUS lawful collectors (demo-safe)")
    ap.add_argument("command", nargs="?", default="run", choices=["run", "list"])
    ap.add_argument("--target", action="append", default=[], help="Target (repeatable)")
    ap.add_argument("--adapter", action="append", default=[], help="Adapter (repeatable)")
    args = ap.parse_args(argv)
    if args.command == "list":
        print(json.dumps(sorted(REGISTRY), indent=2))
        return 0
    result = run(targets=args.target or None, adapters=args.adapter or None)
    print(json.dumps(result, indent=2))
    ok = all(len(o.get("source_id", "")) > 0 for o in result["observations"])
    return 0 if (result["observations"] and ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
