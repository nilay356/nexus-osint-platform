# NEXUS — Ethical OSINT Investigation Platform

> Production-ready, entity-centric OSINT platform: search, graph analysis,
> investigation workspaces, watchlists/alerts, and audit-trailed collaboration.
> **API-first** (FastAPI) + **Next.js** frontend. See [ARCHITECTURE.md](ARCHITECTURE.md).

> **DEMO_MODE default:** `DEMO_MODE=true` runs the API fully in-memory on
> **synthetic data only** — `example.com / example.org / example.net`,
> `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` (RFC 5737 TEST-NETs).
> No live scraping, no real PII. See [docs/DEMO_MODE.md](docs/DEMO_MODE.md).

## Screenshots

| View | Preview |
|---|---|
| Dashboard | `![Dashboard](docs/assets/dashboard.png)` *(placeholder — add screenshot)* |
| Search | `![Search](docs/assets/search.png)` *(placeholder — add screenshot)* |
| Entity graph | `![Graph](docs/assets/graph.png)` *(placeholder — add screenshot)* |
| Investigation | `![Investigation](docs/assets/investigation.png)` *(placeholder — add screenshot)* |

## Quickstart (DEMO_MODE — no DB required)

```bash
# 1. Backend — installs deps, runs API in-memory on synthetic data
pip install -r apps/api/requirements.txt
DEMO_MODE=true uvicorn apps.api.src.main:app --reload
# API: http://localhost:8000 | Docs: http://localhost:8000/docs
# Health: curl -fsS http://localhost:8000/healthz

# 2. Frontend (new terminal)
cd apps/web && npm install && npm run dev
# Web: http://localhost:3000 (set NEXT_PUBLIC_API_URL=http://localhost:8000)
```

Smoke-test the demo API:

```bash
curl -fsS "http://localhost:8000/api/v1/search?q=example.com"
```

## Full stack (Docker Compose — prod parity)

```bash
cp .env.example .env   # demo-safe defaults (DEMO_MODE=true)
docker compose up --build
```

| Service | URL | Health |
|---|---|---|
| web | http://localhost:3000 | `GET /` |
| api | http://localhost:8000 | `GET /healthz`, `GET /readyz` |
| worker | background | polls `api:8000/readyz` |
| postgres | localhost:5432 | `pg_isready` |
| redis | localhost:6379 | `redis-cli ping` |
| opensearch | http://localhost:9200 | `GET /` |

`DEMO_MODE=true` keeps the API in-memory; postgres/redis/opensearch are
present for integration testing and prod parity only.

## Architecture

Full design: [ARCHITECTURE.md](ARCHITECTURE.md) — tech decisions (§2),
repo layout (§3), API boundaries (§4), DB (§5), search (§6), security (§7),
deployment (§8), build order (§9), agent file-ownership lanes (§10).

```
web (:3000) → api (:8000) → postgres (:5432), redis (:6379), opensearch (:9200)
worker + beat share the api image (CMD override)
```

## API

Base URL `/api/v1`. Auth: `Authorization: Bearer <jwt>` or `X-API-Key: <key>`.
Envelope `{ data, meta, error }`. **35 paths / 45 operations** (live app;
OpenAPI at `/openapi.json`). Full table: [docs/API.md](docs/API.md).

## Docs

| Doc | Content |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design (source of intent) |
| [docs/API.md](docs/API.md) | Route reference (verified vs live app) |
| [docs/DB.md](docs/DB.md) | Postgres DDL, roles, migration DAG |
| [docs/SEARCH.md](docs/SEARCH.md) | Dual-path search (PG + OpenSearch) |
| [docs/SECURITY.md](docs/SECURITY.md) | Threat model, findings, guardrails |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Compose, Vercel, Render/Railway/Fly, K8s |
| [docs/DEMO_MODE.md](docs/DEMO_MODE.md) | Synthetic-data rules |
| [docs/COLLECTORS.md](docs/COLLECTORS.md) | Lawful collector adapters |
| [docs/GRAPH.md](docs/GRAPH.md) | Graph vocabulary + traversal |
| [docs/TESTING.md](docs/TESTING.md) | pytest / typecheck / build gates |
| [docs/UI.md](docs/UI.md) | Design system + theme tokens |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Lanes, demo-guard, PR rules |

## Deploy

| Target | What | Detail |
|---|---|---|
| Vercel | frontend (`apps/web`) | `NEXT_PUBLIC_API_URL` → prod API |
| Render / Railway / Fly | backend (`apps/api/Dockerfile`) | health path `/healthz`; `DEMO_MODE=false` + managed PG/Redis/OpenSearch |
| Managed data | Postgres / Redis / OpenSearch | Neon/Supabase/RDS · Upstash · AWS OpenSearch Serverless |
| K8s (optional) | self-hosted | `infra/k8s/` (`nexus-api` + web); probes `/healthz` `/readyz` |

Details: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Testing

```bash
python -m pytest apps/api/tests collectors/ -q   # backend (DEMO_MODE=true, no DB)
cd apps/web && npx tsc --noEmit && npm run build  # frontend gates
```

## Contributing

One lane per PR, `demo-guard` must pass (no real domains/IPs/emails).
See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

Never commit `.env` or real secrets — `.env.example` holds placeholders only.
Report findings per [docs/SECURITY.md](docs/SECURITY.md).
