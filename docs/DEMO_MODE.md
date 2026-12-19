# DEMO_MODE — Synthetic Data Only

> Default: `DEMO_MODE=true`. The API runs fully in-memory — no Postgres, Redis,
> or OpenSearch required. Set `DEMO_MODE=false` + real `DATABASE_URL` only for
> integration/prod (see [DEPLOYMENT.md](DEPLOYMENT.md)).

## What DEMO_MODE does

- **In-memory store** seeded from `apps/api/src/core/demo.py` (no DB connection).
- **Collectors short-circuit** to synthetic generators — zero network calls.
- **Search runs in-memory** (`build_demo_corpus()`, 32 entities) when OpenSearch
  is unreachable; ranking mirrors production boosts.

## Synthetic-data allowlist (only these appear in demo)

| Kind | Allowed values |
|---|---|
| Hostnames | `*.example.com`, `*.example.org`, `*.example.net` |
| IPs | `192.0.2.0/24` (TEST-NET-1), `198.51.100.0/24` (TEST-NET-2), `203.0.113.0/24` (TEST-NET-3) |
| Emails | `*@example.*` (anything else redacted to `[redacted]`) |

Anything else — real domains, non-TEST-NET IPs, SSN-like patterns — fails the
CI `demo-guard` check (`infra/docker/demo-guard.sh`) and the runtime validator.
Seed scripts (`infra/seed/seed_demo.py`) refuse to run with `DEMO_MODE=false`
unless passed `--force-live-ack` (which still seeds synthetic-only fixtures).

## Run it

```bash
cp .env.example .env   # DEMO_MODE=true by default
pip install -r apps/api/requirements.txt
DEMO_MODE=true uvicorn apps.api.src.main:app --reload
curl -fsS "http://localhost:8000/api/v1/search?q=example.com"
```

## Leaving demo mode (operators)

```
DEMO_MODE=false
DATABASE_URL=...      # managed Postgres (run `alembic upgrade head` first)
REDIS_URL=...         # managed Redis
OPENSEARCH_URL=...    # managed OpenSearch
JWT_SECRET=...        # >=32 random bytes via secret manager, never .env files
```

`DEMO_MODE=false` never seeds. Rotate `JWT_SECRET` / `API_KEY_SALT` via the
platform secret manager.
