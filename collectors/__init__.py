"""NEXUS collectors package — lawful, demo-safe adapters."""
from .base import (
    Collector, DemoGuardError, LiveFetchRefused, Normalizer, Observation,
    Provenance, RateLimiter, RateLimitedError, Source, Validator,
    run_pipeline, to_opensearch_doc,
)
from .run import REGISTRY, build_all, run

__all__ = ["Collector", "DemoGuardError", "LiveFetchRefused", "Normalizer",
           "Observation", "Provenance", "RateLimiter", "RateLimitedError",
           "Source", "Validator", "REGISTRY", "build_all", "run",
           "run_pipeline", "to_opensearch_doc"]
