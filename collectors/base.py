"""NEXUS collector pipeline base.

Lawful pipeline: Collector -> Normalizer -> Validator -> Provenance -> DB sink -> OpenSearch sink.

Rules:
- DEMO_MODE=true (default): every adapter returns SYNTHETIC fixtures only
  (example.com / example.org / TEST-NET-1/2/3). Zero network calls.
- Live mode (DEMO_MODE=false): adapters may fetch ONLY public endpoints,
  respecting robots.txt, ToS, and per-adapter rate limits. No credential
  theft, no auth bypass, no dark-web crawling (raises LiveFetchRefused).
- Collectors have ZERO DB imports (ARCHITECTURE.md S9): sinks are injected
  callables, so this module stays a pure function layer.
"""

from __future__ import annotations

import abc
import os
import re
import time
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Sequence
from urllib import robotparser


# ---------------------------------------------------------------------------
# Demo-mode + demo-guard
# ---------------------------------------------------------------------------

def is_demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "true").strip().lower() in ("1", "true", "yes", "on")


DEMO_HOST_RE = re.compile(r"(^|\.)example\.(com|org|net)$", re.IGNORECASE)
DEMO_IP_RES = [
    re.compile(r"^192\.0\.2\.\d{1,3}$"),      # TEST-NET-1 (RFC5737)
    re.compile(r"^198\.51\.100\.\d{1,3}$"),   # TEST-NET-2
    re.compile(r"^203\.0\.113\.\d{1,3}$"),    # TEST-NET-3
]
# Any other dotted-quad / hostname found in demo output is a guard violation.
IPV4_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
HOST_RE = re.compile(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", re.IGNORECASE)
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


class DemoGuardError(ValueError):
    """Raised when a non-demo hostname/IP/PII leaks into demo output."""


class RateLimitedError(RuntimeError):
    """Raised when an adapter exceeds its per-minute call budget."""


class LiveFetchRefused(RuntimeError):
    """Raised when a live fetch would violate ToS/robots/scope policy."""


def _host_is_demo(host: str) -> bool:
    return bool(DEMO_HOST_RE.search(host.strip().lower().rstrip(".")))


def _ip_is_demo(ip: str) -> bool:
    return any(r.match(ip) for r in DEMO_IP_RES)


def assert_demo_safe_text(text: str) -> str:
    """Fail closed: any real-world host/IP/SSN in demo text is a violation.

    Returns the text unchanged when safe (also redacts non-demo emails).
    """
    if SSN_RE.search(text):
        raise DemoGuardError("demo-guard: SSN-like pattern blocked")
    for ip in IPV4_RE.findall(text):
        if not _ip_is_demo(ip):
            raise DemoGuardError(f"demo-guard: non-demo IP blocked: {ip}")
    for host in HOST_RE.findall(text):
        h = host.lower()
        # Skip tokens that are part of already-validated demo IPs or emails handled below.
        if _host_is_demo(h):
            continue
        # Allow bare TLD-like tokens that are clearly not real hosts? No — fail closed,
        # but ignore the synthetic documentation hosts themselves.
        raise DemoGuardError(f"demo-guard: non-demo host blocked: {host}")
    return text


def redact_emails(text: str) -> str:
    """Redact non-demo emails; keep example.* addresses (fixtures)."""
    def _sub(m: re.Match) -> str:
        addr = m.group(0)
        domain = addr.split("@", 1)[1].lower()
        if _host_is_demo(domain):
            return addr
        return "[redacted]"
    return EMAIL_RE.sub(_sub, text)


# ---------------------------------------------------------------------------
# Data shapes (plain dicts stay OpenSearch/PG friendly)
# ---------------------------------------------------------------------------

@dataclass
class Source:
    id: str
    name: str
    kind: str  # dns/cert/github/web/dataset/whois/breach/manual
    url: str | None = None
    reliability: int = 60  # 0..100, ethical guardrail: every observation links one
    meta: dict = field(default_factory=dict)


@dataclass
class Observation:
    entity_ref: str          # entity name or id the observation is about
    content: str
    source_id: str
    confidence: int = 70     # 0..100
    observed_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    meta: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "entity_ref": self.entity_ref,
            "content": self.content,
            "source_id": self.source_id,
            "confidence": self.confidence,
            "observed_at": self.observed_at,
            "meta": dict(self.meta),
        }


# ---------------------------------------------------------------------------
# Rate limiter (per-adapter token bucket; Redis-backed in prod workers)
# ---------------------------------------------------------------------------

class RateLimiter:
    """Sliding-window limiter: `calls_per_min` executions per `key`."""

    def __init__(self, calls_per_min: int = 30) -> None:
        self.calls_per_min = calls_per_min
        self._hits: dict[str, list[float]] = defaultdict(list)

    def acquire(self, key: str) -> None:
        now = time.time()
        window = self._hits[key]
        cutoff = now - 60.0
        window = [t for t in window if t > cutoff]
        if len(window) >= self.calls_per_min:
            raise RateLimitedError(
                f"rate limit exceeded for {key}: {self.calls_per_min}/min"
            )
        window.append(now)
        self._hits[key] = window

    def reset(self) -> None:
        self._hits.clear()


# ---------------------------------------------------------------------------
# robots.txt / ToS gate (live mode only; demo mode never hits network)
# ---------------------------------------------------------------------------

def robots_allows(url: str, user_agent: str = "NEXUS-OSINT/1.0") -> bool:
    """Check robots.txt before any live fetch. Network failures -> refuse."""
    from urllib.parse import urlparse

    try:
        parts = urlparse(url)
        robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
        rp = robotparser.RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except Exception:
        return False  # fail closed


# ---------------------------------------------------------------------------
# Pipeline stages
# ---------------------------------------------------------------------------

class Normalizer:
    """Deterministic text normalization (shared by all adapters)."""

    MAX_LEN = 2000

    @staticmethod
    def normalize(text: str) -> str:
        t = unicodedata.normalize("NFKD", text)
        t = "".join(c for c in t if not unicodedata.combining(c))
        t = re.sub(r"\s+", " ", t).strip()
        return t[: Normalizer.MAX_LEN]

    @staticmethod
    def normalize_name(name: str) -> str:
        return Normalizer.normalize(name).lower()


class Validator:
    """Schema + ethical validation. Every observation MUST link a source."""

    @staticmethod
    def validate(obs: Observation, known_source_ids: Sequence[str]) -> Observation:
        if not obs.source_id:
            raise ValueError("validator: observation missing source_id")
        if obs.source_id not in set(known_source_ids):
            raise ValueError(f"validator: unknown source_id {obs.source_id!r}")
        if not obs.content or not obs.content.strip():
            raise ValueError("validator: observation content empty")
        if not (0 <= obs.confidence <= 100):
            raise ValueError("validator: confidence must be 0..100")
        if not obs.entity_ref or not obs.entity_ref.strip():
            raise ValueError("validator: observation missing entity_ref")
        if is_demo_mode():
            assert_demo_safe_text(obs.entity_ref + " " + obs.content)
            if SSN_RE.search(obs.content):
                raise DemoGuardError("validator: SSN blocked")
        return obs

    @staticmethod
    def validate_source(src: Source) -> Source:
        if not src.id or not src.name or not src.kind:
            raise ValueError("validator: source needs id/name/kind")
        if not (0 <= src.reliability <= 100):
            raise ValueError("validator: source reliability must be 0..100")
        return src


class Provenance:
    """Attaches source linkage + collection metadata to every observation."""

    @staticmethod
    def attach(obs: Observation, collector_name: str, method: str = "demo-synthetic",
               extra: dict | None = None) -> dict:
        doc = obs.to_dict()
        doc["content"] = redact_emails(Normalizer.normalize(doc["content"]))
        meta = dict(doc.get("meta") or {})
        meta.update({
            "collector": collector_name,
            "method": method,
            "demo_mode": is_demo_mode(),
            "collected_at": datetime.now(timezone.utc).isoformat(),
        })
        if extra:
            meta.update(extra)
        doc["meta"] = meta
        return doc


# ---------------------------------------------------------------------------
# Collector base class
# ---------------------------------------------------------------------------

class Collector(abc.ABC):
    """Base adapter. Subclasses implement `demo_collect`; live fetch is opt-in."""

    name: str = "base"
    kind: str = "manual"
    reliability: int = 60
    calls_per_min: int = 30  # rate-limit budget
    source_id: str = "src-manual"

    def __init__(self, rate_limiter: RateLimiter | None = None) -> None:
        self.limiter = rate_limiter or RateLimiter(self.calls_per_min)

    # -- override points ----------------------------------------------------
    @abc.abstractmethod
    def demo_collect(self, target: str) -> tuple[Source, list[Observation]]:
        """Pure-synthetic collection. No network. Demo-safe fixtures only."""
        raise NotImplementedError

    def live_collect(self, target: str) -> tuple[Source, list[Observation]]:
        """Lawful live collection. Default: refuse (adapters opt in explicitly)."""
        raise LiveFetchRefused(
            f"{self.name}: live fetch not implemented; run with DEMO_MODE=true"
        )

    # -- template method ----------------------------------------------------
    def collect(self, target: str) -> tuple[Source, list[Observation]]:
        self.limiter.acquire(self.name)
        target = Normalizer.normalize(target)
        if is_demo_mode():
            return self.demo_collect(target)
        return self.live_collect(target)

    def source_for(self, suffix: str, name: str, url: str | None = None,
                   reliability: int | None = None) -> Source:
        return Validator.validate_source(Source(
            id=f"{self.source_id}-{suffix}" if suffix else self.source_id,
            name=name, kind=self.kind, url=url,
            reliability=self.reliability if reliability is None else reliability,
        ))


# ---------------------------------------------------------------------------
# Pipeline runner: Collector -> Normalizer -> Validator -> Provenance -> sinks
# ---------------------------------------------------------------------------

DbSink = Callable[[dict], None]        # receives OpenSearch/PG-ready observation doc
OsSink = Callable[[dict], None]        # receives OpenSearch index doc
SourceSink = Callable[[dict], None]


@dataclass
class PipelineResult:
    collector: str
    observations: list[dict] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def run_pipeline(collector: Collector, targets: Sequence[str],
                 db_sink: DbSink | None = None,
                 os_sink: OsSink | None = None,
                 source_sink: SourceSink | None = None) -> PipelineResult:
    """Run the full lawful pipeline for one collector over `targets`."""
    result = PipelineResult(collector=collector.name)
    seen_sources: dict[str, dict] = {}
    for target in targets:
        try:
            source, observations = collector.collect(target)
            src_doc = {
                "id": source.id, "name": source.name, "kind": source.kind,
                "url": source.url, "reliability": source.reliability,
                "meta": dict(source.meta),
            }
            if source.id not in seen_sources:
                seen_sources[source.id] = src_doc
                result.sources.append(src_doc)
                if source_sink:
                    source_sink(src_doc)
            for obs in observations:
                Validator.validate(obs, [source.id])
                doc = Provenance.attach(obs, collector.name)
                doc["reliability"] = source.reliability  # denormalized guardrail
                result.observations.append(doc)
                if db_sink:
                    db_sink(doc)
                if os_sink:
                    os_sink(to_opensearch_doc(doc))
        except (DemoGuardError, RateLimitedError, LiveFetchRefused, ValueError) as exc:
            result.errors.append(f"{target}: {type(exc).__name__}: {exc}")
    return result


def to_opensearch_doc(obs_doc: dict) -> dict:
    """Project a pipeline observation doc to the `nexus_entities_v1`-style doc."""
    return {
        "entity_ref": obs_doc.get("entity_ref"),
        "observations_text": obs_doc.get("content", ""),
        "source_id": obs_doc.get("source_id"),
        "reliability": obs_doc.get("reliability"),
        "confidence": obs_doc.get("confidence"),
        "observed_at": obs_doc.get("observed_at"),
        "collector": (obs_doc.get("meta") or {}).get("collector"),
    }


__all__ = [
    "Collector", "DemoGuardError", "LiveFetchRefused", "Normalizer", "Observation",
    "PipelineResult", "Provenance", "RateLimiter", "RateLimitedError", "Source",
    "Validator", "assert_demo_safe_text", "is_demo_mode", "redact_emails",
    "robots_allows", "run_pipeline", "to_opensearch_doc",
]
