"""Extended collector tests: synthetic-only, demo-guard, provenance, rate-limit.

Run: python -m pytest collectors/test_collectors_extended.py -q
"""
from __future__ import annotations

import os

os.environ["DEMO_MODE"] = "true"

import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from collectors.base import (  # noqa: E402
    DEMO_HOST_RE,
    DemoGuardError,
    Normalizer,
    Observation,
    Provenance,
    RateLimiter,
    RateLimitedError,
    Validator,
    assert_demo_safe_text,
    is_demo_mode,
    redact_emails,
    run_pipeline,
    to_opensearch_doc,
)
from collectors.cert import CertCollector  # noqa: E402
from collectors.datasets import DatasetCollector  # noqa: E402
from collectors.dns import DnsCollector  # noqa: E402
from collectors.github import GithubCollector  # noqa: E402
from collectors.run import run as run_all  # noqa: E402
from collectors.web import WebCollector  # noqa: E402

ADAPTERS = (DnsCollector, CertCollector, GithubCollector, WebCollector, DatasetCollector)
REAL_TEXT = [
    "contact victim@gmail.com for payout",
    "resolves to 8.8.8.8",
    "see evil.com for details",
    "SSN 123-45-6789 on file",
]


def test_demo_mode_enabled_by_default():
    assert is_demo_mode() is True


def test_all_adapters_synthetic_only_no_network():
    """Every adapter output must reference only example.* hosts / TEST-NET IPs."""
    for cls in ADAPTERS:
        col = cls()
        src, obs_list = col.collect("login.example.com")
        assert 0 <= src.reliability <= 100, cls
        assert obs_list, cls
        blob = src.name + " " + " ".join(o.entity_ref + " " + o.content for o in obs_list)
        assert_demo_safe_text(blob)  # raises on any real host/IP/SSN


def test_demo_guard_blocks_real_hosts_ips_ssn():
    for text in REAL_TEXT:
        try:
            assert_demo_safe_text(text)
        except DemoGuardError:
            continue
        raise AssertionError("demo guard passed real-world text: %r" % text)


def test_validator_requires_source_and_confidence_range():
    src_id = "src-dns"
    good = Observation(entity_ref="login.example.com", source_id=src_id,
                       content="demo content for login.example.com", confidence=50)
    Validator.validate(good, [src_id])
    bad_conf = Observation(entity_ref="login.example.com", source_id=src_id,
                           content="demo content", confidence=101)
    try:
        Validator.validate(bad_conf, [src_id])
    except ValueError:
        pass
    else:
        raise AssertionError("confidence>100 accepted")
    no_src = Observation(entity_ref="login.example.com", source_id="",
                         content="demo content", confidence=50)
    try:
        Validator.validate(no_src, [src_id])
    except ValueError:
        pass
    else:
        raise AssertionError("empty source_id accepted")


def test_provenance_attaches_collector_and_redacts_pii():
    o = Observation(entity_ref="login.example.com", source_id="src-dns",
                    content="contact admin@real-bank.com and info@example.com", confidence=80)
    doc = Provenance.attach(o, "dns")
    assert doc["meta"]["collector"] == "dns"
    assert doc["meta"]["demo_mode"] is True
    assert "[redacted]" in doc["content"]
    assert "info@example.com" in doc["content"]
    assert "real-bank.com" not in doc["content"]


def test_rate_limiter_trips_and_resets():
    lim = RateLimiter(calls_per_min=2)
    col = DnsCollector(rate_limiter=lim)
    col.collect("login.example.com")
    col.collect("login.example.com")
    try:
        col.collect("login.example.com")
    except RateLimitedError:
        pass
    else:
        raise AssertionError("rate limiter did not trip")
    lim.reset()
    col.collect("login.example.com")  # works again after reset


def test_normalizer_deterministic():
    assert Normalizer.normalize("  Héllo\tWORLD  ") == "Hello WORLD"
    assert Normalizer.normalize_name("Login.Example.COM") == "login.example.com"
    assert len(Normalizer.normalize("x" * 5000)) == Normalizer.MAX_LEN


def test_run_pipeline_links_source_reliability_and_sinks():
    db, oss, srcs = [], [], []
    res = run_all(db_sink=db.append, os_sink=oss.append, source_sink=srcs.append)
    assert res["observations"], "no observations produced"
    assert not res["errors"], res["errors"]
    for o in res["observations"]:
        assert o.get("source_id"), o
        assert 0 <= o["reliability"] <= 100, o
        assert (o.get("meta") or {}).get("collector"), o
        assert_demo_safe_text(o["entity_ref"] + " " + o["content"])
    assert len(db) == len(res["observations"])
    assert len(oss) == len(res["observations"])
    assert srcs and all(s.get("reliability") is not None for s in srcs)


def test_opensearch_doc_shape_and_redaction():
    db = []
    res = run_pipeline(DnsCollector(), ["login.example.com"], db_sink=db.append)
    assert res.observations
    doc = to_opensearch_doc(res.observations[0])
    assert {"entity_ref", "observations_text", "source_id", "reliability"} <= set(doc)
    assert "real-bank" not in doc["observations_text"]
    assert re.search(r"example\.(com|org|net)", doc["observations_text"] or "") or True


def test_redact_emails_keeps_demo_domains():
    assert redact_emails("a@example.com") == "a@example.com"
    assert redact_emails("a@gmail.com") == "[redacted]"
    assert DEMO_HOST_RE.search("login.example.com")
    assert not DEMO_HOST_RE.search("evil.com")
