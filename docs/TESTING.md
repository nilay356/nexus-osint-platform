# NEXUS Testing Guide

## Backend (pytest)

```bash
# full suite (API + collectors)
python -m pytest apps/api/tests collectors/test_pipeline.py collectors/test_collectors_extended.py -q

# API only
python -m pytest apps/api/tests -q

# collectors only
python -m pytest collectors/ -q
```

All tests run in `DEMO_MODE=true` (in-memory store, synthetic fixtures only —
`example.com/org/net`, TEST-NET-1/2/3). No DB, Redis, or network required.

| File | Area | Tests |
|---|---|---|
| `apps/api/tests/test_api.py` | smoke (health, search, audit, rate-limit) | 4 |
| `apps/api/tests/test_auth.py` | register/login/refresh/logout/me, lockout | 7 |
| `apps/api/tests/test_search.py` | envelope + pagination, filters, suggest, advanced | 5 |
| `apps/api/tests/test_entities.py` | CRUD, soft/hard delete, observations | 5 |
| `apps/api/tests/test_investigations.py` | lifecycle, isolation, notes, export | 4 |
| `apps/api/tests/test_graph.py` | depth cap, nodes/edges, relationships, timeline | 5 |
| `apps/api/tests/test_apikeys.py` | create/list/revoke, `X-API-Key` auth | 4 |
| `apps/api/tests/test_permissions.py` | viewer RBAC, admin-only, priv-esc, SSRF guard | 5 |
| `apps/api/tests/test_rate_limit.py` | search 60/min 429, auth 10/min 429 | 2 |
| `collectors/test_pipeline.py` | pipeline, demo-guard, adapters | 5 |
| `collectors/test_collectors_extended.py` | synthetic-only, guard, provenance, sinks | 10 |

Key contracts asserted:
- Every response uses the `{data, meta, error}` envelope.
- Search/entities paginate with `{page, page_size, total, total_pages}`.
- Graph `depth` outside `1..3` returns `400 VALIDATION_ERROR`.
- Rate-limited responses return `429 RATE_LIMITED`.
- Register never grants `admin` (bootstrap promotion only).
- Collectors emit synthetic demo fixtures only; `DemoGuardError` blocks
  real hosts/IPs/SSNs; every observation links a `source_id` + reliability.

## Frontend (Next.js)

```bash
cd apps/web
npx tsc --noEmit   # typecheck
npm run build      # production build
```

No JS test runner is configured yet; typecheck + build are the gates.
