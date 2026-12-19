# NEXUS OSINT Platform — Architecture

> Version: 1.0.0 (architecture_001) | Date: 2026-10-07 | Status: APPROVED FOR IMPLEMENTATION
> Demo constraint: `DEMO_MODE=true` — synthetic data ONLY (example.com, 192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24). No live scraping, no real PII.

---

## 1. Vision & Non-Goals

**Vision:** Production-ready, ethical OSINT investigation platform: entity-centric search, graph analysis, watchlists/alerts, audit-trailed collaboration.

**In scope:**
- Entity search (people, domains, IPs, orgs, socials, breaches, certs) over demo synthetic corpus
- Investigation workspaces with saved entities, notes, graph
- Watchlists + notifications (in-app + webhook)
- API-first backend with API keys + RBAC
- Full audit logging for every mutating action

**Non-goals (v1):**
- No live internet collectors hitting real targets (all collectors return seeded synthetic data when `DEMO_MODE=true`)
- No bulk export of PII, no automated doxxing, no dark-web crawling
- No multi-region active-active; single-region deploy with read replicas
- No native mobile apps; responsive web only

**Ethical guardrails:**
- Every `observations` row must link to a `sources` row with `reliability` score.
- Blocked patterns: SSN regex, non-demo emails auto-redacted, disallow non-RFC5737 IPs in demo seeds.
- Rate limits stricter on export + search endpoints.
- `audit_logs` immutable (append-only, no UPDATE/DELETE grants for app role).

---

## 2. Tech Decisions

| Concern | Choice | Rationale | Alternative rejected |
|---|---|---|---|
| Frontend | Next.js 14 App Router (React 18, TS strict) + Tailwind | SSR for search SEO, file routing, Vercel/Docker portability | Vite SPA — worse SSR, more custom routing |
| Styling | Tailwind CSS + CSS vars for theme | Enforces theme tokens centrally | MUI — heavy, fights custom dark theme |
| Backend | FastAPI (Python 3.12) + Pydantic v2 + SQLAlchemy 2.0 async | Fast to build, OpenAPI auto-gen, async PG driver | NestJS — team Python strength for OSINT parsing |
| DB | PostgreSQL 16 (primary store) | Relational integrity for entities/relationships/investigations, pg_trgm for fuzzy search | Mongo — loses join integrity for graph |
| Search index | OpenSearch 2.x | Full-text relevance, faceting, analyzers; AWS-compatible | Elasticsearch licensing risk; Postgres FTS insufficient at scale |
| Cache/Queue | Redis 7 (cache + Celery/RQ broker) | Single op for cache, rate-limit counters, job queue | RabbitMQ — extra op without need |
| Workers | Celery (or Dramatiq) + Redis broker, separate `workers/` image | Retry, beat scheduling for watchlist checks | In-process background tasks — no durability |
| Auth | JWT access (15m) + rotating refresh (httpOnly cookie) + API keys (SHA-256 stored) | Stateless API scaling, long-lived programmatic access | Session-only — breaks API use case |
| Validation | Zod (web) + Pydantic (api) with shared JSON-schema contract in `packages/contracts` | Single source of truth for entity shapes | Ad-hoc validation — drift |
| Monorepo | pnpm workspaces + Turborepo | Shared TS types/config, one CI pipeline | Separate repos — version drift |
| Containers | Docker Compose (dev) + Kubernetes (prod) / single VM fallback | Dev-prod parity | Bare-metal scripts — not reproducible |
| Migrations | Alembic (backend) | Reviewable SQL, CI-gated | Raw SQL files — no downgrade discipline |
| Testing | Vitest+Playwright (web), pytest+httpx (api) | Fast unit + contract + e2e | Jest — slower, ESM friction |
| Observability | OpenTelemetry → Prometheus/Grafana + Loki; Sentry both apps | Traces across web→api→worker | Custom logging — no correlation |

**Theme tokens (mandatory, all UI):**
```css
:root {
  --bg: #07090D; --surface: #0D1117; --border: #1F2937;
  --primary: #B7FF3C; --secondary: #5EE7FF;
  --text: #F5F7FA; --muted: #8B949E;
}
```
Tailwind config must extend these as `bg`, `surface`, `border`, `primary`, `secondary`. Contrast: primary on bg ≥ 7:1 for body text; muted only for secondary text ≥ 4.5:1 on surface.

---

## 3. Repo Structure (Scaffolding Target)

```
nexus/
├── apps/
│   ├── web/                  # Next.js 14 frontend
│   │   ├── app/              # routes: (auth)/login, dashboard, search, entities/[id], investigations/[id], watchlists, settings, api-docs
│   │   ├── components/       # ui/, search/, graph/, investigations/, watchlists/
│   │   ├── lib/              # api-client.ts, auth.ts, theme.ts, demo-data.ts
│   │   ├── styles/globals.css
│   │   ├── public/
│   │   ├── next.config.js  tailwind.config.ts  tsconfig.json  Dockerfile
│   ├── api/                  # FastAPI backend
│   │   ├── src/
│   │   │   ├── main.py       # app factory, middleware, router mount
│   │   │   ├── core/         # config.py, security.py, deps.py, rate_limit.py, demo.py
│   │   │   ├── routers/      # auth, entities, search, investigations, watchlists, notifications, admin, export
│   │   │   ├── models/       # sqlalchemy models (one file per table)
│   │   │   ├── schemas/      # pydantic schemas (request/response)
│   │   │   ├── services/     # search_service, entity_service, graph_service, watchlist_service, audit_service
│   │   │   ├── collectors/   # base.py + demo_* collectors (shim layer)
│   │   │   ├── workers/      # tasks.py, beat_schedule.py
│   │   │   └── db/           # session.py, migrations (alembic/)
│   │   ├── tests/            # unit, integration, contract
│   │   ├── pyproject.toml  Dockerfile  alembic.ini
├── workers/                  # (alt) if split from api image: re-exports apps/api workers; keep single image v1
├── collectors/               # standalone collector shims (demo data generators) — imported by api
│   ├── demo_breach.py  demo_dns.py  demo_social.py  demo_cert.py
├── packages/
│   ├── contracts/            # OpenAPI yaml + JSON schemas + TS types (generated)
│   ├── config/               # eslint, tsconfig.base, tailwind.preset
│   └── ui/                   # shared React primitives (Button, Card, Badge) with theme
├── docker-compose.yml          # dev compose (root): pg, redis, opensearch, api, web, worker
├── infra/
│   ├── docker/                 # Docker helpers (demo-guard.sh); compose lives at repo root
│   ├── k8s/                  # deployments, services, ingress, cronjob (watchlist-check)
│   └── seed/                 # demo seed scripts (entities, observations, sources)
├── docs/
│   ├── API.md  DB.md  SEARCH.md  SECURITY.md  DEPLOYMENT.md  DEMO_MODE.md
├── .agent/                   # agent task files, file-ownership registry
├── ARCHITECTURE.md (this file)
├── package.json (pnpm workspace)  turbo.json  .env.example
```

**Scaffolding rule for this task:** create directories + `.gitkeep` only. No app code. Downstream agents own implementation per §10.

---

## 4. API Boundaries

Base URL: `/api/v1`. Auth: `Authorization: Bearer <jwt>` or `X-API-Key: <key>`. All responses JSON envelope `{ data, meta, error }`.

| Router | Endpoints | Notes |
|---|---|---|
| `auth` | `POST /auth/register, /auth/login, /auth/refresh, /auth/logout, GET /auth/me` | bcrypt (cost 12), lockout 5 fails/15m, refresh rotation |
| `entities` | `GET /entities?type=&q=&page=`, `GET /entities/{id}`, `POST /entities`, `PATCH /entities/{id}`, `DELETE /entities/{id}` | RBAC: analyst+ can create; admin can hard-delete (else soft) |
| `search` | `GET /search?q=&type=&page=&sort=`, `GET /suggest?q=`, `POST /search/advanced` | Rate limit 60/min/IP + 300/min/user; every query → `saved_searches` optional + audit |
| `observations` | `GET /entities/{id}/observations`, `POST /entities/{id}/observations` | Must reference `source_id`; PII redaction hook |
| `graph` | `GET /entities/{id}/graph?depth=2`, `POST /relationships`, `DELETE /relationships/{id}` | Depth capped at 3; cycle guard |
| `investigations` | CRUD `/investigations`, `POST /investigations/{id}/entities`, `POST /investigations/{id}/notes` | Owner + collaborators only (row-level check) |
| `watchlists` | CRUD `/watchlists`, `/watchlists/{id}/items`, `POST /watchlists/{id}/check` | Check enqueues worker job |
| `notifications` | `GET /notifications`, `PATCH /notifications/{id}/read` | Polling + WS optional v2 |
| `export` | `POST /export/investigation/{id}` (csv/json/pdf-job) | Strictest limit 5/hr; audit + watermark |
| `admin` | `GET /admin/audit-logs`, `GET /admin/users`, API-key mgmt | Admin-only middleware |
| `health` | `GET /healthz`, `GET /readyz` | No auth; used by K8s probes |

**Conventions:**
- Pagination: `?page=1&page_size=20` (max 100); response `meta: { page, page_size, total, total_pages }`.
- Errors: `{ error: { code, message, details } }` with codes `VALIDATION_ERROR, NOT_FOUND, FORBIDDEN, RATE_LIMITED, DEMO_MODE_RESTRICTED`.
- Versioning: URL path v1; breaking changes → v2, never in-place.
- Contracts: `packages/contracts/openapi.yaml` is source of truth; `api` generates it, `web` type-checks against it in CI (`openapi-typescript`).

---

## 5. Database Architecture (DB architecture)

**Engine:** PostgreSQL 16. **Roles:** `nexus_app` (CRUD, no DDL, no direct `audit_logs` UPDATE/DELETE), `nexus_migrate` (DDL via Alembic only), `nexus_ro` (read-only dashboards). **Extensions:** `pgcrypto`, `pg_trgm`.

### 5.1 ER Overview

```
users 1──* sessions, api_keys, investigations, saved_searches, watchlists, notifications, audit_logs
entities 1──* observations, relationships (as source/target), investigation_entities, watchlist_items
sources 1──* observations
investigations 1──* investigation_entities
watchlists 1──* watchlist_items
```

### 5.2 Tables (13 required + 1 enum note)

1. **users** — `id UUID PK, email CITEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, full_name TEXT, role TEXT NOT NULL DEFAULT 'analyst' CHECK (role IN ('admin','analyst','viewer')), is_active BOOL DEFAULT true, created_at/updated_at TIMESTAMPTZ`.
   Indexes: `UNIQUE(email)`, `idx_users_role`.
2. **sessions** — `id UUID PK, user_id FK→users ON DELETE CASCADE, refresh_token_hash TEXT NOT NULL, user_agent TEXT, ip INET, expires_at TIMESTAMPTZ NOT NULL, revoked BOOL DEFAULT false, created_at`. Index `idx_sessions_user`.
3. **api_keys** — `id UUID PK, user_id FK, name TEXT, key_hash TEXT UNIQUE (SHA-256), prefix TEXT (first 8 chars for display), scopes TEXT[] DEFAULT '{read}', expires_at, last_used_at, revoked BOOL, created_at`. Index `idx_api_keys_user`.
4. **entities** — `id UUID PK, type TEXT CHECK (type IN ('person','domain','ip','organization','social','breach','certificate','other')), name TEXT NOT NULL, normalized_name TEXT NOT NULL, description TEXT, risk_score SMALLINT CHECK 0..100, tags TEXT[], meta JSONB DEFAULT '{}', created_by FK→users, created_at/updated_at, deleted_at NULL (soft delete)`. Indexes: `GIN(tags)`, `GIN(meta)`, `trgm(normalized_name)`, `idx_entities_type`.
5. **observations** — `id UUID PK, entity_id FK→entities CASCADE, source_id FK→sources, content TEXT NOT NULL, observed_at TIMESTAMPTZ, confidence SMALLINT 0..100, meta JSONB, created_by FK, created_at`. Index `idx_obs_entity_time(entity_id, observed_at DESC)`, FTS via OpenSearch sync.
6. **sources** — `id UUID PK, name TEXT NOT NULL, url TEXT, kind TEXT (whois/dns/breach/social/cert/manual), reliability SMALLINT 0..100, last_checked_at, meta JSONB, created_at`. Index `idx_sources_kind`.
7. **relationships** — `id UUID PK, source_id FK→entities CASCADE, target_id FK→entities CASCADE, relation_type TEXT (owns/uses/affiliated/related/points_to), strength SMALLINT, evidence TEXT, created_by FK, created_at, CHECK(source_id != target_id)`. Indexes both FKs + `UNIQUE(source_id,target_id,relation_type)`.
8. **investigations** — `id UUID PK, title TEXT NOT NULL, description TEXT, status TEXT DEFAULT 'open' CHECK (status IN ('open','closed','archived')), owner_id FK→users, collaborators UUID[] DEFAULT '{}', is_shared BOOL DEFAULT false, created_at/updated_at`. Index `idx_inv_owner`.
9. **investigation_entities** — `id UUID PK, investigation_id FK CASCADE, entity_id FK CASCADE, note TEXT, added_by FK, added_at, UNIQUE(investigation_id, entity_id)`.
10. **saved_searches** — `id UUID PK, user_id FK CASCADE, query TEXT NOT NULL, filters JSONB DEFAULT '{}', notify BOOL DEFAULT false, created_at`. Index `idx_saved_user`.
11. **watchlists** — `id UUID PK, user_id FK CASCADE, name TEXT NOT NULL, description TEXT, cadence TEXT DEFAULT 'daily' CHECK (cadence IN ('hourly','daily','weekly')), enabled BOOL DEFAULT true, webhook_url TEXT NULL, created_at/updated_at`.
12. **watchlist_items** — `id UUID PK, watchlist_id FK CASCADE, entity_id FK CASCADE, threshold SMALLINT DEFAULT 0, last_notified_at, UNIQUE(watchlist_id, entity_id)`.
13. **notifications** — `id UUID PK, user_id FK CASCADE, kind TEXT (watchlist/system/export), title TEXT, body TEXT, ref_type TEXT, ref_id UUID NULL, is_read BOOL DEFAULT false, created_at`. Index `idx_notif_user_read(user_id, is_read, created_at DESC)`.
14. **audit_logs** — `id BIGSERIAL PK, actor_id FK→users NULL (system), action TEXT NOT NULL (login/search.create/entity.update/export/watchlist.check…), resource_type TEXT, resource_id TEXT, ip INET, user_agent TEXT, diff JSONB, created_at DEFAULT now()`. Append-only: `REVOKE UPDATE,DELETE ON audit_logs FROM nexus_app`. BRIN index on `created_at`, btree on `(resource_type, resource_id)`.

Full DDL lives in `docs/DB.md` (downstream DB agent). Migration order must respect FK DAG: users → sessions/api_keys → sources → entities → observations/relationships → investigations → investigation_entities → saved_searches/watchlists → watchlist_items → notifications → audit_logs.

---

## 6. Search Architecture

**Dual path:** Postgres (exact/filtered lookup) + OpenSearch (relevance full-text).

- **Index:** `nexus_entities_v1` with fields `name (edge_ngram + keyword), description, tags, type, risk_score, observations_text (joined), updated_at`. Analyzer: standard + lowercase + asciifolding; edge_ngram tokenizer (min 2, max 20) for suggest.
- **Write path:** API write → PG commit → outbox event → worker (`index_entity` task) → OpenSearch `index` (idempotent by entity id). Failure → retry with backoff ×5 → DLQ + `admin` alert.
- **Read path:** `GET /search` → parse `q/type/sort` → if `q` empty → PG filtered list; else OpenSearch `multi_match` (boost name^3, tags^2, description^1) + `term` filter on type + `range` on risk_score → hydrate from PG (or Redis cache `search:{hash}` TTL 60s) → return.
- **Suggest:** `GET /suggest` → OpenSearch `completion` suggester on `name_suggest`, limit 8, <50ms p95 target.
- **Sync:** Nightly `reindex --full` job compares PG count vs index count; drift >1% pages admin.
- **Demo corpus:** `infra/seed/demo_*.json` (~500 entities, ~2000 observations) with RFC5737-only fixtures; no real domains.

---

## 7. Security Architecture

- **AuthN:** Argon2/bcrypt passwords; JWT HS256/RS256 access 15m; refresh opaque token SHA-256 stored in `sessions`; rotation on each use; API keys `nex_<prefix>_<secret>`, only hash persisted.
- **AuthZ:** RBAC roles `admin > analyst > viewer`; row-level: investigations visible iff owner/collaborator/`is_shared`; watchlists/notifications owner-scoped; enforced in `deps.py:get_current_user` + service-layer checks + tests.
- **Transport:** TLS everywhere (prod); HSTS; cookies `Secure; HttpOnly; SameSite=Lax`.
- **Input:** Pydantic strict + Zod; max body 1MB; HTML sanitized (bleach/dompurify); SQL via parameterized ORM only.
- **Rate limits (Redis token bucket):** search 60/min/IP, auth 10/min/IP, export 5/hr/user, watchlist-check 10/hr/user. `429` with `Retry-After`.
- **Secrets:** `.env` never committed; `.env.example` documents `DEMO_MODE, DATABASE_URL, REDIS_URL, OPENSEARCH_URL, JWT_SECRET, API_KEY_SALT`. Prod via vault/K8s secrets.
- **Audit:** every POST/PATCH/DELETE + login + export writes `audit_logs` synchronously (or outbox if worker down → fail-closed for exports).
- **Headers:** CSP `default-src 'self'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin`, `Permissions-Policy` minimal.
- **Demo-mode enforcement:** if `DEMO_MODE=true`, collectors short-circuit to synthetic generators; any non-demo hostname/IP in seed → CI `demo-guard` check fails build.

---

## 8. Deployment Architecture

**Dev (Compose):**
```
web(:3000) → api(:8000) → pg(:5432), redis(:6379), opensearch(:9200)
worker (celery) + beat share api image with CMD override
```
One command: `docker compose -f docker-compose.yml up --build` (repo-root compose file). Seeding: `pnpm seed:demo`.

**Prod (K8s, single region):**
- `deploy/web` (2+ replicas, HPA 50% CPU), `deploy/api` (3+ replicas), `deploy/worker` (2+), `cronjob/watchlist-check` + `cronjob/reindex`.
- Stateful: managed Postgres (RDS/Cloud SQL, PITR enabled), managed Redis, managed OpenSearch (or self-hosted STS).
- Ingress NGINX + cert-manager; `/` → web, `/api` → api; WebSocket optional sticky.
- Config: K8s Secrets for JWT/DB; ConfigMap for `DEMO_MODE=false/true`, log level, CORS origins.
- Pipeline: GitHub Actions `ci.yml` (lint→typecheck→test→demo-guard→build) → `cd.yml` (push image, rolling deploy, `alembic upgrade head`, smoke `/healthz` + `/api/v1/search?q=demo`).
- Backups: PG daily snapshot (7d retain); OpenSearch snapshot to S3; tested restore quarterly.
- Scaling targets: p95 search <400ms @100 rps; worker lag <30s; uptime 99.5%.

---

## 9. Dependency Graph (Build Order)

```
00 infra/docker + .env.example + contracts (openapi stub)
  └─> 01 db (Alembic migrations for 13 tables) ──blocks──> 02 api-core (config, auth, deps, demo-guard)
        └─> 03 search+entities+graph routers ──blocks──> 04 investigations/watchlists/notifications/export
              └─> 05 workers (index, watchlist-check, reindex) + seed data
                    └─> 06 web (theme → layout → search UI → entity page → graph → investigations → watchlists → settings)
                          └─> 07 e2e + hardening (rate-limit, audit, demo-guard) + deploy manifests
```

No cycles: `web` never imports `api/src`; only `packages/contracts`. `api` never imports `web`. `collectors/` has zero DB imports (pure functions returning dicts).

---

## 10. File Ownership (Agent Lanes — Avoid Conflicts)

| Lane / Agent | Owns (exclusive write) | May read |
|---|---|---|
| architect (this task) | `ARCHITECTURE.md`, `docs/` stubs, scaffolding `.gitkeep` | everything |
| db-agent | `apps/api/src/models/*`, `apps/api/src/db/*`, `docs/DB.md`, `infra/seed/*` | ARCHITECTURE §5 |
| api-agent | `apps/api/src/routers/*`, `schemas/*`, `services/*`, `core/*`, `docs/API.md` | contracts, models |
| search-agent | OpenSearch mapping, `services/search_service.py`, `routers/search.py`, `docs/SEARCH.md` | models, seed |
| worker-agent | `apps/api/src/workers/*`, `collectors/*`, beat schedule | services |
| web-agent | `apps/web/**/*`, `packages/ui/*`, theme | contracts/openapi |
| security-agent | `core/security.py`, `deps.py`, rate-limit, `docs/SECURITY.md`, demo-guard CI | all |
| deploy-agent | `infra/docker/*`, `infra/k8s/*`, CI workflows, `docs/DEPLOYMENT.md` | all |
| qa-agent | `**/tests/**`, e2e specs, demo-guard assertions | all |

Merge rule: one lane per PR; CI must pass `demo-guard` (no real domains/IPs/emails outside allowlist) before merge.

---

## 11. Verification & Acceptance (For QA Agent)

- [ ] `ARCHITECTURE.md` exists, ≥200 lines, covers §§1–12 (this doc).
- [ ] All 13 tables documented with keys/indexes (§5); migration DAG has no cycles.
- [ ] `GET /api/v1/search` contract + rate limits defined (§4, §7).
- [ ] Theme tokens exact hex (§2); `DEMO_MODE=true` behavior defined (§1, §7).
- [ ] Directory scaffolding exists with `.gitkeep` in each leaf (see §3).
- [ ] `docs/` stubs: API, DB, SEARCH, SECURITY, DEPLOYMENT, DEMO_MODE.
- [ ] No app implementation code in this task (scaffolding only).

---

## 12. Risks & Open Questions

| Risk | Mitigation |
|---|---|
| OpenSearch ops burden | Start with single-node + snapshot; move to managed service before prod |
| Graph depth explosion | Cap depth=3, paginate edges (max 200), worker pre-compute 2-hop neighborhoods |
| Audit table growth | Monthly partition by `created_at`, 1-yr hot retention → cold storage |
| Demo data leaking to prod | `demo-guard` CI + `DEMO_MODE` runtime assert; seed scripts refuse `DEMO_MODE=false` without `--force-live-ack` |

Open questions for downstream: (1) WS vs polling for notifications v2? (2) PDF export lib (weasyprint vs headless chrome)? (3) Managed OpenSearch vendor choice? Default: polling, weasyprint, AWS OpenSearch Serverless.

---

*End of ARCHITECTURE.md — downstream agents: follow §9 order and §10 lanes. When in doubt, prefer the simpler, auditable option.*
