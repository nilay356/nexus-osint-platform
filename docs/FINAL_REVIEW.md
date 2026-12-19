# NEXUS — Final Independent Review (final_001)

Date (UTC): 2026-10-07 | Mode: DEMO_MODE=true | Reviewer: FINAL REVIEW AGENT (read-only, fixed nothing)
Scope: full repo — frontend build, backend startup, migrations, search, auth/authz, API, collectors, graph, tests, docker, env, docs, security.

## Verdict: CONDITIONAL PASS (demo-ready, not prod-ready)

Backend API is solid and fully verified. Frontend builds and typechecks but remains
partly placeholder (local demo corpus, static admin/dashboard). No secrets leaked.
Details and FAIL items below — all are frontend-integration / prod-ops gaps, none block a synthetic-only demo.

## Results per area

| Area | Verdict | Evidence |
|---|---|---|
| Backend startup (DEMO_MODE) | PASS | `TestClient(app)`: `GET /healthz` 200 `{"status":"ok"}`, `GET /readyz` 200 `{"store":"demo"}`. `uvicorn` path per README works. |
| Migrations structure | PASS | `apps/api/src/db/migrations/versions/0001_initial.py` single revision `0001_initial`, `down_revision=None`; covers 14 tables in FK-DAG order matching ARCHITECTURE §5 (users→sessions/api_keys→sources→entities→observations/relationships→investigations→investigation_entities→saved_searches/watchlists→watchlist_items→notifications→audit_logs); extensions pgcrypto/pg_trgm/citext. Single-head, no cycles. Prod DB not exercised (no live PG here) — structural review only. |
| Search | PASS (API) / FAIL (UI wiring) | API: `GET /api/v1/search?q=example.com` 200 returns ent-001 login.example.com; `GET /api/v1/search/suggest?q=exam` 200; `POST /api/v1/search/advanced` 200. Mapping file `infra/opensearch/nexus_entities_v1.mapping.json` present; `infra/opensearch/sync.py` present. UI: `apps/web/app/search/page.tsx` + `lib/demo-data.ts` filter 6 local `ent-demo-*` rows, never calls the API (QA BUG-005 confirmed, still open). |
| Auth/AuthZ | PASS (backend) / FAIL (frontend gates) | Backend verified: register 201 → login 200 → `/auth/me` 200; unauth `/entities` 401; analyst → `/admin/audit-logs` 403; bad graph depth (`depth=99`) 400 `depth must be 1..3`. RBAC + depth cap enforced server-side. Frontend: `/admin`, `/dashboard` render static placeholders with no client-side RBAC gate (QA BUG-004 confirmed). NOTE: QA BUG-002 "dead login button" is FIXED — `components/forms.tsx:LoginForm.onSubmit` now POSTs `/auth/login`, stores JWT, redirects to /dashboard. |
| API surface | PASS | Live `/openapi.json`: **35 paths / 45 operations**, byte-identical path set to `packages/contracts/openapi.json` (`spec==live: True`, diff empty). Matches README claim 35/45. Correct suggest path is `/api/v1/search/suggest` (bare `/api/v1/suggest` 404s — probe-path confusion only, QA BUG-006 info). |
| Collectors | PASS with note | `DnsCollector().collect('login.example.com')` returns synthetic `(Source, [Observation])`; demo corpus in `core/demo.py` is 12 entities / 5 observations / 3 rels, all `example.*` + RFC5737 TEST-NETs. `GithubCollector` in DEMO_MODE returns synthetic text even for `evil.com` input (does not refuse/echo-attack; acceptable for demo but no hard demo-guard refusal at adapter layer — negative-case tests in `collectors/test_pipeline.py` cover guard at validation layer). `github.com` strings in `collectors/github.py` are API-endpoint URLs, not scraped targets. `169.254.169.254` in `core/security.py:120-122` is an SSRF blocklist entry, not a live call. |
| Graph | PASS (backend) / FAIL (ID mismatch) | `services/graph_service.py`: `MAX_DEPTH=3`, `MAX_EDGES/NODES=200`, cycle guard, vocab + legacy map. `GET /entities/ent-001/graph` works; `depth=99` correctly 400. Frontend `GraphExplorer` defaults to backend `ent-001` (good) but other frontend fixtures use `ent-demo-*` namespace which the backend does not know (QA BUG-001 confirmed: `/entities/ent-demo-001` has no backend row). |
| Tests | PASS | `python -m pytest apps/api/tests collectors/ -q` → **56 passed in ~19s** (exceeds QA report's 41; all green). |
| Frontend gates | PASS | `apps/web`: `npx tsc --noEmit` exit 0; `npm run build` exit 0, all 12 routes prerendered (`/`, `/_not-found`, `/admin`, `/api-docs`, `/dashboard`, `/entities/[id]` +6 static, `/graph`, `/investigations/[id]`, `/login`, `/search`, `/settings`, `/watchlists`). |
| Docker / K8s | PASS (structural) | `docker-compose.yml`: **6 services** (postgres, redis, opensearch, api, worker, web), all with healthchecks; `api`/`worker` share `apps/api/Dockerfile`; `web` has `apps/web/Dockerfile`. `infra/k8s/api.yaml` + `web.yaml` present. Images not built here (Windows host, no daemon check) — Dockerfiles + compose syntax reviewed only. |
| Env / secrets | PASS | No `.env` committed. `.env.example` placeholders only (`changeme-local-only`, `...-xxxxxxxx`). Secret-pattern scan: only hits are the grep-pattern strings inside `docs/SECURITY.md` audit section (self-documenting, not credentials). `demo-guard.sh` logic reviewed (placeholder check + credential/SSN scan of `infra/seed docs/DEMO_MODE.md docs/SECURITY.md .env.example` + strict `.env` absence); `sh` unavailable on this Windows host so script not executed, patterns manually verified. |
| Docs | PASS | All 11 docs present: API, DB, SEARCH, SECURITY, DEPLOYMENT, DEMO_MODE, COLLECTORS, GRAPH, TESTING, UI, QA + README/ARCHITECTURE/CONTRIBUTING. API route table, DB DDL/DAG, search dual-path, threat model, deploy targets all documented. Screenshots in README are placeholders (acknowledged in-repo). |
| Security posture | PASS (demo) | Bcrypt passwords, JWT 15m + rotating refresh, API-key SHA-256, per-route rate limits, audit logs, SSRF/HTML guards in `core/security.py`, CORS `*` default flagged for prod (demo-ok). No live scraping in DEMO_MODE. Not pentested; prod needs TLS/HSTS/secret-manager/Redis-backed limits (memory fallback in demo). |

## Remaining limitations (not fixed — read-only review)

1. Frontend/backend demo ID mismatch (`ent-demo-*` vs `ent-001…`) — entity links from search break against the API.
2. Search/Admin/Dashboard/Watchlists/Settings pages largely static/local — API-backed wiring outstanding.
3. `GithubCollector` demo path synthesizes for any input rather than refusing non-demo targets at the adapter.
4. `CORS_ORIGINS=*`, in-memory rate-limit/audit store, SQLite-less demo store — prod must set explicit origins + managed PG/Redis/OpenSearch with `DEMO_MODE=false`.
5. Docker images not built, no live PG/Redis/OpenSearch integration run, no browser E2E — verification is TestClient + unit + build only.
6. README screenshots are placeholders.

## Verification log (all run from scratch)

- `python -m pytest apps/api/tests collectors/ -q` → 56 passed
- `npx tsc --noEmit` (apps/web) → exit 0
- `npm run build` (apps/web) → exit 0, 12 routes
- TestClient: `/healthz` 200, `/readyz` 200, `/openapi.json` 35 paths, `/api/v1/search?q=example.com` 200, `/api/v1/search/suggest` 200, register/login/me 201/200/200, unauth 401, admin-as-analyst 403, graph depth=99 → 400
- `openapi.json` paths 35 / ops 45; live ≡ committed spec
- compose services 6; required files 20/20 present; `.env` absent
- secret scan: no real credentials; demo-domain/IP scan: only benign hits (API endpoint URL, negative-test fixtures, SSRF blocklist)
