# SECURITY — NEXUS (owned by security-agent)

Threat model: OSINT API (FastAPI) + Next.js web + lawful collectors. In scope:
SQLi, XSS, CSRF, SSRF, command injection, path traversal, auth/authz flaws,
rate-limit bypass, secret leakage, unsafe URL fetch, CORS, headers, validation,
mass assignment. Out of scope: offensive exploitation, real-secret handling.

## Findings & fixes (severity → status)

| # | Finding | Severity | Fix applied |
|---|---------|----------|-------------|
| 1 | CORS `allow_origins=["*"]` + `allow_credentials=True` (`apps/api/src/main.py:18`) — browsers reject; leaks Bearer tokens cross-origin. | HIGH | Wildcard now forces `allow_credentials=False`; methods/headers allowlisted; `max_age=600`. Set `CORS_ORIGINS` to explicit web origin in prod. |
| 2 | Missing hardening headers (no `X-Frame-Options`, CSP, HSTS, COOP/CORP). | MEDIUM | Middleware now sends `X-Frame-Options: DENY`, `CSP: default-src 'none'; frame-ancestors 'none'`, `COOP/CORP: same-origin`, HSTS on https, `Cache-Control: no-store`. Kept `nosniff`, strict referrer, `Permissions-Policy`. |
| 3 | SSRF in `collectors/web.py:live_collect` — any `http(s)` URL fetched, redirects followed, no private-IP/DNS check, weak `Content-Type` handling. | CRITICAL | New `core/security.py:validate_fetch_url()` — scheme allowlist, userinfo ban, private/loopback/link-local/reserved/multicast block, DNS-resolve re-check (fail closed), length cap. `live_collect` refuses redirects (no-follow handler), enforces text content-type, 10 s timeout, HTML-sanitized excerpt. |
| 4 | SSRF via `watchlists.webhook_url` — unvalidated stored URL. | HIGH | `validate_webhook_url()` (https-only + same SSRF guard) enforced in `routers/watchlists.py:create_watchlist`; invalid → 400. |
| 5 | `verify_api_key` used `==` (timing side-channel). | MEDIUM | Now `hmac.compare_digest` (`core/security.py`). |
| 6 | JWT `algorithms=[settings.JWT_ALGORITHM]` — env-controlled alg; no `require exp/iat/sub`. | HIGH | Pinned `ALLOWED_JWT_ALGORITHMS=["HS256"]`, `options={"require": ["exp","iat","sub"]}`. PyJWT already verifies `exp`. |
| 7 | First-registered user auto-granted `admin` (`routers/auth.py`) — privilege escalation / mass assignment. | CRITICAL | Registration always creates `analyst`. Bootstrap admins out-of-band only. |
| 8 | No rate limit on `/auth/refresh`, `/auth/logout` — refresh-token brute force. | MEDIUM | Added shared `_auth_rl` (10/60s per IP+path) to both. |
| 9 | Login lockout + weak email handling — `strip().lower()` only, no format check. | LOW | `validate_email()` (regex, 254-char cap) on register/login; invalid → 400, not counted as failed login. |
| 10 | API-key expiry never checked; scopes never enforced (`deps.py`). | HIGH | `_resolve_user` now rejects expired keys (401); new `require_scopes(*scopes)` / `require_write_scope` helper — JWT sessions pass, API-key callers must hold required scopes. Wire `require_write_scope` onto mutating routes as next step. |
| 11 | Stored XSS — observation/entity content returned raw; `web.py` stripped tags with bare regex, unescaped. | MEDIUM | `sanitize_html()` (strip tags → collapse → `html.escape`) used for live excerpts; JSON API stays escaped-by-contract — frontend must use `textContent`, never `innerHTML` (see `api-client.ts` note below). |
| 12 | CSV formula injection in `routers/export.py` (`=cmd\|...` in entity names). | MEDIUM | `sanitize_csv_cell()` — strips CR/LF, prefixes `=,+,-,@,TAB` cells with `'`. |
| 13 | `Content-Length` parsing crash (`int(clen)` unguarded) + 413 bypass with chunked bodies. | LOW | Guarded `try/except` → 400 on malformed length. Chunked-body cap remains a known limitation (see §5). |
| 14 | `api-client.ts` — token via in-memory arg (good), but no CSRF/SameSite note, verbose error passthrough. | LOW | No code change (frontend read-only for this task). Recommendation: keep token in memory (never `localStorage`), truncate server errors before display, set `credentials:"omit"`. |
| 15 | Weak default `JWT_SECRET` / `API_KEY_SALT` usable outside demo. | MEDIUM | `.env.example` contains placeholders only (verified). Recommendation: refuse startup when `DEMO_MODE=false` and secrets are <32 bytes or still `changeme` (operator task, not yet coded). |

No SQLi surface (no raw SQL — in-memory store/Pydantic only; DB agent owns `models/`).
No command injection surface (no `shell`/`subprocess`/`os.system` in API path).
No path traversal surface (IDs are dict keys, never joined to filesystem).

## AuthN / AuthZ audit

- Access token: HS256 JWT, 15-min expiry, `sub/role/iat/exp/jti`. Verified with pinned alg.
- Refresh: opaque `token_urlsafe(48)`, SHA-256(salt+raw) stored, single-use rotation, 7-day expiry.
- API keys: `nex_<prefix>_<secret>`, hash-stored, prefix indexed; expiry+revocation enforced; scopes recorded, `require_scopes` available.
- RBAC: `get_current_user` (401 closed), `require_roles`/`require_admin` (403 closed); viewers blocked from create/update in entities/investigations/watchlists/graph; investigations use owner/collaborator/`is_shared`/admin gate with 404-on-denied (no ID oracle); export re-checks membership; notifications scoped to owner; admin routes admin-only.
- Login brute force: per-IP+email sliding window (5 fails/15 min → 429) + global auth RL.

## SSRF allowlist policy

- Demo mode (`DEMO_MODE=true`, default): zero network calls — synthetic `example.*` / TEST-NET fixtures only.
- Live mode: `validate_fetch_url` allowlist = public `http(s)` only; deny private/loopback/link-local/reserved/multicast/unspecified, userinfo, over-long URLs, unresolvable hosts; redirects refused; `robots.txt` checked fail-closed; 1 MB cap; identifying UA.
- Webhooks: `https` only.

## Headers & CORS (current)

```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Content-Security-Policy: default-src 'none'; frame-ancestors 'none'
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Resource-Policy: same-origin
Strict-Transport-Security: max-age=31536000; includeSubDomains  (https only)
Cache-Control: no-store
CORS: explicit origins + credentials; wildcard ⇒ credentials off
```

## Validation & mass assignment

- Pydantic-constrained enums/ranges on entity/investigation/watchlist/relationship inputs.
- Role/status never client-settable (register role fixed; investigation patch allowlists `title/description/status`; entity patch allowlists 5 fields).
- Email regex, URL guards, CSV/HTML sanitizers in `core/security.py`.

## Secrets audit

- `grep -rniE "BEGIN (RSA )?PRIVATE KEY|AKIA|ghp_|xoxb-|sk-live|passwd|real.*secret" --exclude-dir=.git` → no hits outside placeholders.
- `.env.example` = placeholders only, never real credentials. No `.env` committed.
- Passwords bcrypt(12); tokens/keys hash-stored; audit log carries metadata only, never tokens/hashes.

## Rate limiting

- In-memory sliding window (`limit/window/key_prefix`, per-IP or per-user+path). Auth 10/60s, search 60/60s, export 5/h per-user, watchlist-check 10/h per-user. Exceed → `429 RATE_LIMITED` with `retry_after`. Login lockout independent. Prod must swap to Redis (documented in `rate_limit.py`).

## Known limitations / next recommendations

1. Enforce `require_write_scope` on all mutating routers; define `read/write/admin` scope taxonomy.
2. Refuse startup when `DEMO_MODE=false` with default/weak `JWT_SECRET`/`API_KEY_SALT` (<32 bytes or `changeme`).
3. Move rate limiter to Redis; honor `X-Forwarded-For` only behind trusted proxy allowlist.
4. Add CSRF tokens + `SameSite=Lax` if cookie auth is ever introduced (Bearer/API-key today ⇒ low CSRF risk).
5. Frontend: escape all server strings (`textContent`), truncate API error bodies, keep tokens in memory.
6. Add authenticated SSRF live-fetch endpoint tests in CI; run `pip-audit` / `npm audit` on release.

## Verification (this task)

- `grep` secrets: clean.
- SSRF unit check: private/loopback/metadata/`@`-bypass URLs refused; `https://www.example.com/x` structurally accepted (DNS step may refuse offline — fail closed, correct).
- Auth: unauthenticated `/api/v1/entities` → 401; viewer create → 403; first-register role = `analyst`.
- Rate limit: 11 rapid `/auth/login` → 429 on the 11th.
