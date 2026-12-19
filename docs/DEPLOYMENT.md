# DEPLOYMENT

NEXUS targets: **Vercel** (frontend), **Render / Railway / Fly** (backend),
managed **Postgres / Redis / OpenSearch** in prod. Local dev uses `docker-compose.yml`.

## 1. Local (Docker Compose)

```bash
cp .env.example .env        # defaults are demo-safe; DEMO_MODE=true
docker compose up --build   # 6 services: web, api, worker, postgres, redis, opensearch
```

| Service    | URL                   | Healthcheck                        |
|------------|-----------------------|------------------------------------|
| web        | http://localhost:3000 | `GET /`                            |
| api        | http://localhost:8000 | `GET /healthz`, `GET /readyz`      |
| worker     | (background)          | polls `api:8000/readyz`            |
| postgres   | localhost:5432        | `pg_isready`                       |
| redis      | localhost:6379        | `redis-cli ping`                   |
| opensearch | http://localhost:9200 | `GET /`                            |

Validate without starting containers:

```bash
docker compose config --quiet && echo COMPOSE-OK
```

`DEMO_MODE=true` runs the API fully in-memory; postgres/redis/opensearch are
present for integration testing and prod parity only.

## 2. Frontend → Vercel (preferred)

1. Import the repo in Vercel, set **Root Directory** to `apps/web`.
2. Build command `npm run build`, output `.next` (defaults).
3. Environment variables:
   - `NEXT_PUBLIC_API_URL` = prod API URL (e.g. `https://nexus-api.onrender.com`)
4. Deploy. Every PR gets a preview URL automatically.

Self-hosted alternative: `docker build -f apps/web/Dockerfile .` then run on
port 3000, or `kubectl apply -f infra/k8s/web.yaml`.

## 3. Backend → Render / Railway / Fly

All three use `apps/api/Dockerfile` (exposes 8000, `GET /healthz` live,
`GET /readyz` ready). Required env vars (see `.env.example` for the full list):

```
DEMO_MODE=false
DATABASE_URL=...      # managed Postgres
REDIS_URL=...         # managed Redis (Upstash / Railway / managed)
OPENSEARCH_URL=...    # managed OpenSearch (AWS OpenSearch / Elastic Cloud)
JWT_SECRET=...        # ≥32 random bytes, secret manager only
CORS_ORIGINS=https://<vercel-app>.vercel.app
```

- **Render:** New Web Service → Docker → health check path `/healthz`.
  Add managed Postgres + Redis (Key Value) + `OPENSEARCH_URL` to external host.
- **Railway:** New Service from repo, Dockerfile path `apps/api/Dockerfile`,
  add Postgres/Redis plugins, set variables above.
- **Fly:** `fly launch --dockerfile apps/api/Dockerfile --internal-port 8000`,
  `fly checks` on `/healthz`; attach managed PG/Redis via secrets.

Run the worker as a second instance of the same image on the platform
(Render Background Worker / Railway replica / Fly `worker` process group) —
it polls `/readyz` and processes jobs; no extra Dockerfile needed.

After deploy, run migrations then smoke-test:

```bash
alembic -c apps/api/alembic.ini upgrade head
curl -fsS $API_URL/healthz
curl -fsS "$API_URL/api/v1/search?q=demo"
```

CI (`ci.yml`) runs lint → typecheck → test → demo-guard → build;
CD (`cd.yml`) builds/pushes images, migrates, and smoke-tests on every `main` push.

## 4. Managed data services (prod)

| Service    | Option A (managed)        | Option B              | Notes                              |
|------------|---------------------------|-----------------------|------------------------------------|
| Postgres   | Neon / Supabase / RDS     | Render/Railway plugin | `DATABASE_URL`, run alembic first  |
| Redis      | Upstash                   | Render Key Value      | `REDIS_URL`, cache/queues only     |
| OpenSearch | AWS OpenSearch Serverless | Elastic Cloud         | `OPENSEARCH_URL`, index on boot    |

Never run in-cluster postgres/redis/opensearch in prod — compose volumes are
for local dev only. Rotate `JWT_SECRET` / `API_KEY_SALT` via the platform
secret manager, never via `.env` files.

## 5. K8s (optional self-hosted)

```bash
kubectl create secret generic nexus-secrets \
  --from-literal=DATABASE_URL=... --from-literal=REDIS_URL=... \
  --from-literal=OPENSEARCH_URL=... --from-literal=JWT_SECRET=...
kubectl create configmap nexus-config \
  --from-literal=NEXT_PUBLIC_API_URL=https://api.example.com
kubectl apply -f infra/k8s/
kubectl rollout status deploy/nexus-api
curl -fsS https://api.example.com/healthz
```

Probes: liveness `GET /healthz`, readiness `GET /readyz` (no auth, no prefix;
also mirrored under `/api/v1`). Rolling updates use `maxUnavailable: 0`.
