"""Pipeline test: Collector -> Normalizer -> Validator -> Provenance -> sinks.

Run:  python -m pytest collectors/test_pipeline.py -q
      python collectors/test_pipeline.py   (stdlib fallback, no pytest needed)
"""
from __future__ import annotations

import os

os.environ["DEMO_MODE"] = "true"

import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from collectors.base import (
    DemoGuardError, Normalizer, Observation, Provenance, RateLimiter,
    RateLimitedError, Validator, run_pipeline, to_opensearch_doc,
)
from collectors.cert import CertCollector
from collectors.datasets import DatasetCollector
from collectors.dns import DnsCollector
from collectors.github import GithubCollector
from collectors.run import run as run_all
from collectors.web import WebCollector


def _check(name, fn):
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL {name}: {type(exc).__name__}: {exc}")
        return False
    print(f"ok   {name}")
    return True


def test_all_adapters_return_synthetic_with_source():
    for cls in (DnsCollector, CertCollector, GithubCollector, WebCollector, DatasetCollector):
        col = cls()
        src, obs_list = col.collect("login.example.com")
        assert src.id and src.reliability and 0 <= src.reliability <= 100, cls
        assert obs_list, cls
        for o in obs_list:
            Validator.validate(o, [src.id])
            assert o.source_id == src.id


def test_every_pipeline_observation_links_source_with_reliability():
    db, oss, srcs = [], [], []
    res = run_all(db_sink=db.append, os_sink=oss.append, source_sink=srcs.append)
    assert res["observations"], "no observations produced"
    assert not res["errors"], res["errors"]
    for o in res["observations"]:
        assert o.get("source_id"), o
        assert "reliability" in o and 0 <= o["reliability"] <= 100, o
        assert (o.get("meta") or {}).get("collector"), o
    assert len(db) == len(res["observations"])
    assert len(oss) == len(res["observations"])
    assert srcs and all(s.get("reliability") is not None for s in srcs)
    doc = to_opensearch_doc(res["observations"][0])
    assert {"entity_ref", "observations_text", "source_id", "reliability"} <= set(doc)


def test_demo_guard_blocks_real_domains():
    bad = Observation(entity_ref="evil.com", source_id="src-dns",
                      content="resolves to 8.8.8.8", confidence=50)
    try:
        Validator.validate(bad, ["src-dns"])
    except DemoGuardError:
        return
    raise AssertionError("demo guard did not block evil.com / 8.8.8.8")


def test_rate_limit_respected():
    lim = RateLimiter(calls_per_min=2)
    col = DnsCollector(rate_limiter=lim)
    col.collect("login.example.com")
    col.collect("login.example.com")
    try:
        col.collect("login.example.com")
    except RateLimitedError:
        return
    raise AssertionError("rate limiter did not trip on 3rd call")


def test_normalizer_validator_provenance_units():
    assert Normalizer.normalize("  Héllo\tWORLD  ") == "Hello WORLD"
    assert Normalizer.normalize_name("Login.Example.COM") == "login.example.com"
    o = Observation(entity_ref="login.example.com", source_id="src-dns",
                    content="-contact admin@real-bank.com and info@example.com ", confidence=80)
    doc = Provenance.attach(o, "dns")
    assert "[redacted]" in doc["content"] and "info@example.com" in doc["content"]
    assert doc["meta"]["collector"] == "dns"


TESTS = [
    ("adapters-synthetic-with-source", test_all_adapters_return_synthetic_with_source),
    ("pipeline-source-reliability", test_every_pipeline_observation_links_source_with_reliability),
    ("demo-guard-blocks-real", test_demo_guard_blocks_real_domains),
    ("rate-limit-respected", test_rate_limit_respected),
    ("normalizer-validator-provenance", test_normalizer_validator_provenance_units),
]


def main() -> int:
    ok = True
    for name, fn in TESTS:
        ok = _check(name, fn) and ok
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
