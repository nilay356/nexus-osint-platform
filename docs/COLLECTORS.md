# NEXUS Collectors

> DEMO_MODE=true: every adapter returns **synthetic fixtures only**
> (`example.com/org/net`, `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`).
> Zero network calls. Live fetching is opt-in, single-target, robots-checked.

## Pipeline

```
Collector.collect(target)
  -> Normalizer (NFKD, whitespace, 2000-char cap)
  -> Validator (source_id required, confidence 0..100, demo-guard)
  -> Provenance.attach (collector, method, collected_at, email redaction)
  -> DB sink (PG observations insert; in-memory store in demo)
  -> OpenSearch sink (nexus_entities_v1 observations_text doc)
```

Every observation **must** carry `source_id`, and every source carries a
`reliability` score (0..100) — the ethical guardrail from ARCHITECTURE.md §1.
Pipeline docs denormalize `reliability` next to each observation for audit.

## Adapters (`collectors/`)

| Adapter | Module | Kind | Reliability | Rate budget | Demo fixture | Live policy |
|---|---|---|---|---|---|---|
| DNS | `dns.py` | `dns` | 85 | 60/min | A/PTR for `*.example.com` ↔ TEST-NET | stdlib A/AAAA only; AXFR refused |
| Cert transparency | `cert.py` | `cert` | 90 | 20/min | Example-CA certs for `login.example.com` | crt.sh public JSON only, robots-checked |
| GitHub public | `github.py` | `github` | 75 | 10/min | `example-org/*-demo` repos | `api.github.com` public repos only, never private |
| Public webpages | `web.py` | `web` | 65 | 15/min | `www.example.com` snapshots | exact user URL only, robots-checked, 1 MB cap |
| User datasets | `datasets.py` | `dataset` | 60 | 100/min | `DEMO_ROWS` upload fixture | no network (analyst-owned data); PII redaction |

Shared base: `collectors/base.py` (`Collector`, `Normalizer`, `Validator`,
`Provenance`, `RateLimiter`, `robots_allows`, `run_pipeline`).

## Lawful-use rules (all adapters)

1. **ToS/robots respected**: live web/cert fetches call `robots_allows()` first;
   refusal fails closed (`LiveFetchRefused`). GitHub uses the public API with a
   low 10/min budget.
2. **Rate limits respected**: per-adapter sliding-window `RateLimiter`
   (`RateLimitedError` on breach); production workers back this with Redis.
3. **No credential theft**: no login forms, no auth bypass, no private-repo
   access, no paywall circumvention, no dark-web crawling.
4. **PII hygiene**: non-demo emails redacted to `[redacted]`; SSN-like
   patterns rejected (`DemoGuardError`); live dataset uploads keep uploader +
   filename provenance.
5. **Scope**: live adapters fetch ONLY the explicit user-supplied target
   (single host / URL / query). No crawling, no zone transfers.

## Run

```bash
DEMO_MODE=true python -m collectors run
DEMO_MODE=true python -m collectors run --adapter dns --target login.example.com
python -m collectors list
python collectors/test_pipeline.py        # stdlib check (no pytest needed)
python -m pytest collectors/test_pipeline.py -q
```

Output is JSON: `{ collectors, observations[], sources[], errors[] }`.
Each observation has `source_id` + denormalized `reliability`; each source has
`reliability`. Exit code is nonzero when zero observations are produced.

## API / worker wiring (no router/model changes)

- `apps/api/src/collectors/` — thin shims re-exporting `collectors/` plus
  `run_all_demo()` (injected in-memory sinks, zero DB imports at module load).
- `apps/api/src/workers/tasks.py` — `collect_task(adapter, targets)` (demo-safe,
  returns pipeline JSON) and `collect_all_task()`; `beat_schedule.py` — hourly
  demo refresh + nightly reindex stub (celery beat dict, no broker needed).
