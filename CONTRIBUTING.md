# Contributing to NEXUS

## Setup

```bash
cp .env.example .env   # placeholders only — never commit real secrets
pip install -r apps/api/requirements.txt
DEMO_MODE=true uvicorn apps.api.src.main:app --reload
cd apps/web && npm install && npm run dev
```

## Agent lanes (one lane per PR — see ARCHITECTURE.md §10)

| Lane | Owns (exclusive write) |
|---|---|
| db-agent | `apps/api/src/models/*`, `apps/api/src/db/*`, `docs/DB.md`, `infra/seed/*` |
| api-agent | `apps/api/src/routers/*`, `schemas/*`, `services/*`, `core/*`, `docs/API.md` |
| search-agent | OpenSearch mapping, `services/search_service.py`, `routers/search.py`, `docs/SEARCH.md` |
| worker-agent | `apps/api/src/workers/*`, `collectors/*`, beat schedule |
| web-agent | `apps/web/**/*`, `packages/ui/*`, theme |
| security-agent | `core/security.py`, `deps.py`, rate-limit, `docs/SECURITY.md` |
| deploy-agent | `infra/docker/*`, `infra/k8s/*`, CI workflows, `docs/DEPLOYMENT.md` |
| qa-agent | `**/tests/**`, e2e specs, demo-guard assertions |
| docs (this lane) | `README.md`, `CONTRIBUTING.md`, `docs/`, `.env.example` (placeholders only) |

Cross-lane reads are fine; writes outside your lane need the owning lane's review.

## Hard rules

1. **`DEMO_MODE=true` default.** Synthetic fixtures only (`*.example.com/org/net`,
   RFC 5737 TEST-NETs, `*@example.*`). Collectors make zero network calls in demo.
   Seed scripts refuse live mode without `--force-live-ack`. Full rules:
   [docs/DEMO_MODE.md](docs/DEMO_MODE.md).
2. **`demo-guard` must pass before merge.** No real domains, non-TEST-NET IPs,
   non-demo emails, or SSN-like patterns anywhere (code, seeds, or docs).
3. **No secrets in repo.** `.env` never committed. `.env.example` = obvious
   placeholders (`changeme-*`) only.
4. **API envelope.** Every response: `{ data, meta, error }`; errors carry
   `VALIDATION_ERROR | NOT_FOUND | FORBIDDEN | RATE_LIMITED | DEMO_MODE_RESTRICTED`.
   Pagination: `?page=1&page_size=20` (max 100).
5. **Audit everything mutating.** Every POST/PATCH/DELETE + login + export writes
   `audit_logs` (append-only).
6. **RBAC.** `admin > analyst > viewer`; registration never grants `admin`.
7. **Contracts.** `packages/contracts/openapi.json` is generated from the live app —
   regenerate it when routes change and keep [docs/API.md](docs/API.md) in sync.

## PR checklist

- [ ] Single lane touched; CI green (lint → typecheck → test → demo-guard → build)
- [ ] Tests: `python -m pytest apps/api/tests collectors/ -q`; web: `npx tsc --noEmit`
- [ ] No real hosts/IPs/emails/secrets added
- [ ] Docs updated if routes, schema, env vars, or deploy steps changed
