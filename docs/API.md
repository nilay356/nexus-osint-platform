# NEXUS API

Base URL `/api/v1`. Auth: `Authorization: Bearer <jwt>` or `X-API-Key: <key>`.
Envelope: `{ data, meta, error }`. Pagination: `?page=1&page_size=20` (max 100),
`meta: { page, page_size, total, total_pages }`.
Errors: `{ error: { code, message, details } }` with codes
`VALIDATION_ERROR, NOT_FOUND, FORBIDDEN, RATE_LIMITED, DEMO_MODE_RESTRICTED`.

Run (demo, no DB): `pip install -r apps/api/requirements.txt`
then `DEMO_MODE=true uvicorn apps.api.src.main:app --reload`.
OpenAPI: `/openapi.json` (snapshot in `packages/contracts/openapi.json`).

> **Verified 2026-10-07 vs live app** (`app.openapi()`): **35 paths / 45 operations**.
> The committed snapshot `packages/contracts/openapi.json` currently holds
> **34 paths / 44 ops** — it is missing `GET /api/v1/entities/{entity_id}/timeline`
> (implemented in `apps/api/src/routers/graph.py`, confirmed live: unauthenticated
> request returns 401, not 404). Owner: **api-agent** — regenerate the snapshot;
> docs lane is forbidden from touching `packages/` and `apps/`.

## Routes (35 paths)

| Method | Path | Notes |
|---|---|---|
| POST | `/api/v1/auth/register` | always creates `analyst`; 10/min/IP |
| POST | `/api/v1/auth/login` | lockout 5 fails/15m per IP+email |
| POST | `/api/v1/auth/refresh` | rotating opaque refresh, 10/min/IP |
| POST | `/api/v1/auth/logout` | 10/min/IP |
| GET | `/api/v1/auth/me` | current user |
| GET/POST | `/api/v1/auth/api-keys` | create returns `nex_<prefix>_<secret>` once |
| DELETE | `/api/v1/auth/api-keys/{key_id}` | revoke |
| GET/POST | `/api/v1/entities` | list (`?type=&q=&page=`), create (analyst+) |
| GET | `/api/v1/entities/{entity_id}` | detail |
| PATCH | `/api/v1/entities/{entity_id}` | 5 allowlisted fields |
| DELETE | `/api/v1/entities/{entity_id}` | soft delete; `?hard=true` admin-only |
| GET/POST | `/api/v1/entities/{entity_id}/observations` | POST requires `source_id` |
| GET | `/api/v1/search` | `?q=&type=&page=&page_size=&sort=`; 60/min/IP |
| GET | `/api/v1/search/suggest` | completion, limit 8, p95 <50ms |
| POST | `/api/v1/search/advanced` | `{q, type, tags[], min_risk, max_risk, page, page_size, sort}` |
| GET | `/api/v1/entities/{entity_id}/graph` | `?depth=` 1..3 (else 400); max 200 edges/nodes |
| GET | `/api/v1/entities/{entity_id}/timeline` | chronological observations `?limit=50` — **missing from openapi.json snapshot** |
| POST | `/api/v1/relationships` | `relation_type` normalized to canonical edge types |
| DELETE | `/api/v1/relationships/{rel_id}` | |
| GET/POST | `/api/v1/investigations` | owner/collaborator/`is_shared` gated |
| GET/PATCH/DELETE | `/api/v1/investigations/{inv_id}` | |
| POST | `/api/v1/investigations/{inv_id}/entities` | link entity |
| POST | `/api/v1/investigations/{inv_id}/notes` | add note |
| GET/POST | `/api/v1/watchlists` | |
| GET/DELETE | `/api/v1/watchlists/{wl_id}` | no PATCH — toggle via recreate; delete owner-only |
| POST | `/api/v1/watchlists/{wl_id}/items` | link entity (+threshold) |
| POST | `/api/v1/watchlists/{wl_id}/check` | enqueues worker job; 10/hr/user |
| GET | `/api/v1/notifications` | owner-scoped |
| PATCH | `/api/v1/notifications/{notif_id}/read` | mark read |
| POST | `/api/v1/export/investigation/{inv_id}` | `?format=json\|csv`; 5/hr/user; audited + watermarked; CSV formula-sanitized |
| GET | `/api/v1/admin/audit-logs` | admin only (append-only log) |
| GET | `/api/v1/admin/users` | admin only |
| GET | `/api/v1/admin/api-keys` | admin only |
| GET | `/healthz`, `/readyz` | no auth; also mirrored at `/api/v1/healthz`, `/api/v1/readyz` (K8s probes) |

## Rate limits (in-memory demo; Redis in prod)

search 60/min/IP, auth 10/min/IP, export 5/hr/user, watchlist-check 10/hr/user.
`429` returns `RATE_LIMITED` with `details.retry_after`.

## Security / audit

- bcrypt (cost 12), JWT access 15m, rotating opaque refresh, `X-API-Key: nex_<prefix>_<secret>` (SHA-256 stored).
- Lockout: 5 failed logins / 15 min per IP+email.
- RBAC: `admin > analyst > viewer`; investigations owner/collaborator/`is_shared` gated.
- Every POST/PATCH/DELETE + login + export writes `audit_logs` via `services/audit_service.log`
  (append-only; readable at `GET /admin/audit-logs`).

## DEMO_MODE

`DEMO_MODE=true` (or no `DATABASE_URL`) uses the in-memory store seeded from
`core/demo.py` (example.com / 192.0.2.0/24 / 198.51.100.0/24 / 203.0.113.0/24 only).
With Postgres configured, `core/deps.get_db()` is the seam where the DB-agent
SQLAlchemy session plugs in; service interfaces stay unchanged.
