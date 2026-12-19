# NEXUS QA Report (qa_001) — Hostile End-User Verification

Date: 2026-10-07 · DEMO_MODE=true · Scope: read-only audit, fixed nothing.

## Verdict
**STATUS: PASS** — all critical flows verified with evidence; 0 Critical bugs open.
2 High / 2 Medium / 1 Low / 1 Info filed below. Highs are demo-wiring gaps, not data-loss/security holes.

## Evidence matrix
| Check | Result | Evidence |
|---|---|---|
| pytest smoke | 41 passed (18.8s) | `python -m pytest apps/api/tests/ -q` from repo root |
| next build | 18/18 static pages, compiled OK | `npm run build` in apps/web; routes `/`, `/dashboard`, `/search`, `/graph`, `/login`, `/settings`, `/watchlists`, `/admin`, `/api-docs`, `/entities/[id]` (6 demo paths), `/investigations/[id]` |
| typecheck | clean | `npm run typecheck` (tsc --noEmit) exit 0 |
| theme tokens | exact match | `packages/config/tailwind.preset.ts`: bg #07090D, surface #0D1117, elevated #131A24, border #1F2937, primary #B7FF3C, secondary #5EE7FF, text #F5F7FA, muted #8B949E |
| demo synthetic-only | PASS | backend `demo.py` uses only `example.com`, RFC5737 `192.0.2.x/198.51.100.x/203.0.113.x`, `@alexdemo`; frontend `demo-data.ts` + `GraphExplorer.DEMO_GRAPH` same; regex scan for `8.8.8.8/1.1.1.1/gmail.com` → 0 hits; source URLs all `*.example.com` or null |
| auth | PASS (API) / FAIL (UI, see BUG-002) | register 201 → me 200; bad token 401 `Invalid or expired token`; no-auth `/entities` 401; analyst → `/admin/users` 403 `Insufficient role`; validation 422 on bad entity type; body-too-large 413 |
| search | PASS (API) / static-only (UI, see BUG-005) | `GET /api/v1/search?q=example` 200; `suggest?q=ex` 200; `POST /advanced` 200; empty q returns corpus 200; XSS `<script>` → 200 empty set (no reflection) |
| entities/graph/timeline | PASS | `GET /entities/ent-001` 200; `/entities/ent-001/graph?depth=1` 200 with nodes/edges; `/timeline` 200; unknown id → 404 `NOT_FOUND`; observations 200 |
| investigations/export | PASS with caveat (BUG-003) | create 201 (entity_ids ignored); `POST /export/investigation/{id}?format=json` 200 + watermark; csv 200; `format=xml` 400; unknown id 404 |
| security headers | PASS | `readyz` returns nosniff, DENY, strict-origin-when-cross-origin, permissions-policy, `default-src 'none'`, COOP/COEP same-origin, no-store |
| loading/empty/error states | PASS (present) | `app/loading.tsx` role=status spinner+skeleton; `error.tsx` role=alert + Try again; `not-found.tsx` 404 + Back to dashboard; `EntityTable` empty state; `Empty/ErrorState/Spinner` in `@nexus/ui` primitives |
| responsive | PASS (code) | Shell has `md:flex` desktop nav + `md:hidden` mobile scroll nav; grids `sm:2 lg:4`, `md:2`; tables wrapped in `overflow-x-auto` |
| accessibility | PASS baseline, 1 gap | skip-link, `aria-label` nav/main, `aria-current`, labelled search/form fields, `role=status/alert`, table `scope=col` + `caption.sr-only`; gap: `GraphSvg` needs audit for keyboard/focus (not inspected in DOM) |
| navigation | PASS | Shell NAV: dashboard/search/graph/watchlists/api/settings/admin; breadcrumbs on entity + investigation pages; footer demo disclaimer |
| console errors | PASS | `next build` lint+type clean; grep `console.log` in `app/ components/ lib/` → 0 hits (only node_modules/Dockerfile noise); `NEXT_PUBLIC_API_BASE` defaults to localhost (expected) |

## Bug reports

### BUG-001 — High — Frontend demo IDs diverge from backend IDs
- Repro: open `/search` → click any entity → URL `/entities/ent-demo-001`. Backend corpus is `ent-001…ent-012` (`demo.py`); `GraphExplorer` defaults to `ent-001`. Live API has no `ent-demo-*`.
- Expected: one ID namespace, or entity page falls back to live fetch with `notFound()` only after API 404.
- Actual: two corpora; deep links never resolve against live API; graph/entity views disagree.
- Evidence: `apps/web/lib/demo-data.ts:12` (`ent-demo-001`) vs `apps/api/src/core/demo.py:13` (`ent-001`) vs `GraphExplorer.tsx:63` (`useState("ent-001")`).

### BUG-002 — High — Login form never calls the API (dead auth button)
- Repro: `/login` → fill email/password → Sign in → nothing happens (no request, no error, no redirect).
- Expected: POST `/api/v1/auth/login`, store token, redirect or show error.
- Actual: `onSubmit={(e) => e.preventDefault()}`; labelled "Demo only — any credentials stay local".
- Evidence: `apps/web/components/forms.tsx:7-38`. Acceptable for demo only if login route is explicitly marked non-functional (it is, but hostile users will file it as broken).

### BUG-003 — Medium — Investigation create silently drops `entity_ids`
- Repro: `POST /api/v1/investigations {"title":"QA inv","entity_ids":["ent-001"]}` → 201 with `"entity_ids":[]`.
- Expected: 422 on unknown field or honor the field; docs clarify two-step (`POST /{id}/entities`).
- Actual: field silently ignored (`investigations.py:31-33` builds `entity_ids: []`); export CSV then returns header-only.
- Evidence: TestClient `inv_create => 201 … "entity_ids":[]` (this session).

### BUG-004 — Medium — Admin/Watchlists/Settings/Dashboard are static, no RBAC gate
- Repro: visit `/admin` signed-out → full audit table renders with `demo-analyst` rows; dashboard counts hardcoded (`"2"`, `"1"`).
- Expected: admin route gated or calls `/admin/*` with 403 state; dashboard/watchlists bind live API or label static clearly.
- Actual: static placeholders; only graph has live-API-with-fallback pattern.
- Evidence: `apps/web/app/admin/page.tsx`, `watchlists/page.tsx`, `dashboard/page.tsx:20-21`.

### BUG-005 — Low — Search UI is local filter, not `/api/v1/search`
- Repro: `/search?q=example` filters 6 local rows; backend corpus (12 entities) never queried; sort/pagination/advanced absent in UI.
- Expected: wire `SearchForm/EntityTable` to `apiFetch('/search…')` with loading/empty/error states (components exist).
- Actual: works offline, empty state good, but diverges from API behavior (e.g., XSS/injection handling untested in UI).
- Evidence: `EntityTable.tsx:1-13` imports `demoEntities`, no fetch.

### BUG-006 — Info — Probe-path confusion (no code change)
- `/health`, `/api/v1/health` → 404; correct is `/healthz` (+ prefixed). `/graph`, `/export/entities.csv`, `/admin/stats` → 404; correct is `/entities/{id}/graph`, `POST /export/investigation/{id}?format=`, `/admin/users|audit-logs|api-keys`. First probe in this session hit all of these; second probe with correct paths all passed. Recommend API.md route table.

## Not verified (out of scope / tooling)
- Real-browser console errors, focus order, screen-reader pass, color-contrast ratios, mobile-device layout screenshots (no browser tool in this session; build + code inspection only).
- Postgres (non-demo) store, collector live runs, K8s deploys.

## Next recommendation
Fix BUG-001 first (unify demo IDs or make entity/graph pages live-fetch with static fallback like `GraphExplorer`), then BUG-002 (either wire login or remove route from nav), then BUG-003 (reject or honor `entity_ids`). Re-run this checklist after each fix.
