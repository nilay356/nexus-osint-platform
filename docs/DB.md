# NEXUS Database — DB.md (owned by db-agent)

> Engine: **PostgreSQL 16** | ORM: **SQLAlchemy 2.0 async** | Migrations: **Alembic**
> Source of truth for table intent: `ARCHITECTURE.md` §5. This doc is the full DDL reference.

---

## 1. Roles & extensions

| Role | Grants |
|---|---|
| `nexus_migrate` | DDL via Alembic only (`0001_initial.py`) |
| `nexus_app` | CRUD on all tables **except** `UPDATE/DELETE` on `audit_logs` (revoked in migration) |
| `nexus_ro` | `SELECT` only (dashboards) |

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS pg_trgm;    -- trigram fuzzy search
CREATE EXTENSION IF NOT EXISTS citext;     -- case-insensitive email
```

---

## 2. Migration DAG (FK order)

```
users → sessions / api_keys → sources → entities
→ observations / relationships → investigations
→ investigation_entities → saved_searches / watchlists
→ watchlist_items → notifications → audit_logs
```

Single revision: `apps/api/src/db/migrations/versions/0001_initial.py`
(`revision = "0001_initial"`, `down_revision = None`).

```bash
cd apps/api
alembic upgrade head
```

---

## 3. Tables

### 3.1 users
`id UUID PK DEFAULT gen_random_uuid(), email CITEXT UNIQUE NOT NULL,`
`password_hash TEXT NOT NULL, full_name TEXT,`
`role TEXT DEFAULT 'analyst' CHECK (role IN ('admin','analyst','viewer')),`
`is_active BOOL DEFAULT true, created_at/updated_at TIMESTAMPTZ DEFAULT now()`.
Index: `idx_users_role`.

### 3.2 sessions
`id UUID PK, user_id FK→users ON DELETE CASCADE,`
`refresh_token_hash TEXT NOT NULL` (SHA-256 of opaque token),
`user_agent TEXT, ip INET, expires_at TIMESTAMPTZ NOT NULL,`
`revoked BOOL DEFAULT false, created_at`. Index `idx_sessions_user`.

### 3.3 api_keys
`id UUID PK, user_id FK, name TEXT, key_hash TEXT UNIQUE` (SHA-256),
`prefix TEXT` (first 8 chars, display only), `scopes TEXT[] DEFAULT '{read}',`
`expires_at, last_used_at, revoked BOOL, created_at`. Index `idx_api_keys_user`.

### 3.4 sources
`id UUID PK, name TEXT NOT NULL, url TEXT,`
`kind TEXT` (whois/dns/breach/social/cert/manual),
`reliability SMALLINT CHECK 0..100, last_checked_at, meta JSONB DEFAULT '{}',`
`created_at`. Index `idx_sources_kind`.
Every `observations` row must reference a row here (ethical guardrail).

### 3.5 entities (soft-delete)
`id UUID PK, type TEXT CHECK (type IN ('person','domain','ip','organization',`
`'social','breach','certificate','other')), name TEXT NOT NULL,`
`normalized_name TEXT NOT NULL, description TEXT,`
`risk_score SMALLINT CHECK 0..100, tags TEXT[] DEFAULT '{}', meta JSONB DEFAULT '{}',`
`created_by FK→users ON DELETE SET NULL, created_at/updated_at,`
`deleted_at TIMESTAMPTZ NULL` — **NULL = live; all reads filter `deleted_at IS NULL`**.
Indexes: `idx_entities_type`, `idx_entities_deleted_at`,
`idx_entities_normalized_name_trgm` (GIN `gin_trgm_ops`),
`idx_entities_tags_gin` (GIN), `idx_entities_meta_gin` (GIN).

### 3.6 observations
`id UUID PK, entity_id FK→entities ON DELETE CASCADE,`
`source_id FK→sources ON DELETE RESTRICT NOT NULL,`
`content TEXT NOT NULL, observed_at TIMESTAMPTZ, confidence SMALLINT 0..100,`
`meta JSONB, created_by FK, created_at`.
Index `idx_obs_entity_time(entity_id, observed_at DESC)`. FTS via OpenSearch sync.

### 3.7 relationships
`id UUID PK, source_id FK→entities CASCADE, target_id FK→entities CASCADE,`
`relation_type TEXT` (owns/uses/affiliated/related/points_to),
`strength SMALLINT 0..100, evidence TEXT, created_by FK, created_at,`
`CHECK(source_id != target_id)`, `UNIQUE(source_id, target_id, relation_type)`.
Indexes `idx_relationships_source/target`.

### 3.8 investigations
`id UUID PK, title TEXT NOT NULL, description TEXT,`
`status TEXT DEFAULT 'open' CHECK (status IN ('open','closed','archived')),`
`owner_id FK→users CASCADE, collaborators UUID[] DEFAULT '{}',`
`is_shared BOOL DEFAULT false, created_at/updated_at`. Index `idx_inv_owner`.

### 3.9 investigation_entities
`id UUID PK, investigation_id FK CASCADE, entity_id FK CASCADE,`
`note TEXT, added_by FK SET NULL, added_at,`
`UNIQUE(investigation_id, entity_id)`.

### 3.10 saved_searches
`id UUID PK, user_id FK CASCADE, query TEXT NOT NULL,`
`filters JSONB DEFAULT '{}', notify BOOL DEFAULT false, created_at`.
Index `idx_saved_user`.

### 3.11 watchlists
`id UUID PK, user_id FK CASCADE, name TEXT NOT NULL, description TEXT,`
`cadence TEXT DEFAULT 'daily' CHECK (cadence IN ('hourly','daily','weekly')),`
`enabled BOOL DEFAULT true, webhook_url TEXT NULL, created_at/updated_at`.
Index `idx_watchlists_user`.

### 3.12 watchlist_items
`id UUID PK, watchlist_id FK CASCADE, entity_id FK CASCADE,`
`threshold SMALLINT DEFAULT 0 CHECK 0..100, last_notified_at,`
`UNIQUE(watchlist_id, entity_id)`. Indexes on both FKs.

### 3.13 notifications
`id UUID PK, user_id FK CASCADE, kind TEXT` (watchlist/system/export),
`title/body TEXT, ref_type TEXT, ref_id UUID NULL,`
`is_read BOOL DEFAULT false, created_at`.
Index `idx_notif_user_read(user_id, is_read, created_at DESC)`.

### 3.14 audit_logs — APPEND-ONLY
`id BIGSERIAL PK, actor_id FK→users NULL` (system actions),
`action TEXT NOT NULL, resource_type TEXT, resource_id TEXT`
(TEXT so non-UUID resources fit), `ip INET, user_agent TEXT,`
`diff JSONB, created_at DEFAULT now()`.
Enforcement (migration): `REVOKE UPDATE, DELETE ON audit_logs FROM nexus_app`
**plus** trigger `trg_audit_no_update_delete` raising on any UPDATE/DELETE.
Indexes: BRIN `idx_audit_created_brin`, btree `idx_audit_resource`,
`idx_audit_actor`. Hot retention: monthly partition (future), 1-yr → cold storage.

---

## 4. ORM layout

```
apps/api/src/models/        # one module per table + __init__ (registers metadata)
  users.py  sessions.py  api_keys.py  entities.py  sources.py
  observations.py  relationships.py  investigations.py
  investigation_entities.py  saved_searches.py  watchlists.py
  watchlist_items.py  notifications.py  audit_logs.py
apps/api/src/db/
  base.py       # DeclarativeBase
  session.py    # async engine + AsyncSessionLocal + get_db (env-driven, no core dep)
  migrations/   # Alembic env.py, script.py.mako, versions/0001_initial.py
```

---

## 5. Demo seed

`infra/seed/seed_demo.py` (+ generated `demo_data.json`, `seed.sql`).
Guard: runs only with `DEMO_MODE=true` (else refuses unless `--force-live-ack`,
which still seeds synthetic-only); every hostname/IP/email validated against
the allowlist (`*.example.com/org/net`, RFC 5737 TEST-NETs, `*@example.*`).
No network, no live collectors. `DEMO_MODE=false` never seeds.

---

## 6. Verify

```bash
cd apps/api
python -c "from src.models import Base; print(sorted(Base.metadata.tables))"
DEMO_MODE=true python ../../infra/seed/seed_demo.py --sqlite /tmp/nexus_demo.db
pytest -q
```

---

## 7. Portable-type mapping (models ↔ DDL)

The ORM uses generic types so metadata imports and creates on SQLite (tests)
as well as Postgres; the migration renders native PG types:

| Model type | Production DDL |
|---|---|
| `String(320)` email | `CITEXT` |
| `String(45)` ip | `INET` |
| `JSON` scopes/tags/collaborators | `TEXT[]` / `UUID[]` |
| `JSON` meta/filters/diff | `JSONB` |
| `Uuid`-as-`UUID` PKs | `UUID DEFAULT gen_random_uuid()` |
