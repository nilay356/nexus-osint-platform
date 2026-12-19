# SEARCH

> Owner: search-agent | Dual-path: Postgres (exact/filtered) + OpenSearch (relevance). `DEMO_MODE=true` runs fully in-memory — no OpenSearch server required.

## 1. Index

- Name: `nexus_entities_v1` — mapping: `infra/opensearch/nexus_entities_v1.mapping.json`
- Fields: `name` (standard + keyword + edge_ngram 2–20), `description`, `tags` (keyword) + `tags_text`, `type` (keyword), `risk_score` (byte), `observations_text`, `updated_at`, `name_suggest` (completion)
- Analyzer: standard + lowercase + asciifolding; edge_ngram tokenizer (min 2, max 20) for prefix/suggest

## 2. Write path

```
API write → PG commit → outbox event → worker(index_entity) → OpenSearch index (idempotent by entity id)
failure → retry ×5 backoff → DLQ + admin alert
```

## 3. Read path

```
GET /search?q=&type=&page=&sort= → parse → q empty? PG filtered list
  : OpenSearch multi_match (name^3, tags_text^2, description^1, observations_text)
    + edge-ngram clause (boost 2.0) + fuzziness AUTO
    + term filter(type) + range(risk_score) → hydrate PG / Redis search:{hash} TTL 60s
```

DSL builder: `build_opensearch_query()` in `apps/api/src/services/search_service.py`.
PG exact SQL: `pg_exact_sql()` — parameterized, `normalized_name = :q OR LIKE :like OR % :q` (pg_trgm), `LIMIT 100`.

## 4. Endpoints

| Method | Path | Params | Notes |
|---|---|---|---|
| GET | `/api/v1/search` | `q, type, page=1, page_size=20(max 100), sort=relevance\|risk_desc\|name_asc` | envelope `{data, meta, error}`; meta `{page, page_size, total, total_pages, took_ms, backend}` |
| GET | `/api/v1/suggest` | `q, limit=8(max 8)` | completion on name/tags, p95 target <50ms |
| POST | `/api/v1/search/advanced` | `{q, type, tags[], min_risk, max_risk, page, page_size, sort}` | filtered relevance |

## 5. DEMO_MODE (no server)

`search()` auto-selects backend: `DEMO_MODE=true` (default) or OpenSearch unreachable → in-memory corpus (`build_demo_corpus()`, 32 entities, RFC5737-only). Ranking mirrors OS boosts: exact +10, prefix +5, name-token +3, exact-tag +2, desc +1, obs +0.5, fuzzy floor (ratio ≥0.55 × 2.0). Sort ties break by `risk_score desc`.

## 6. Pagination (server-side)

`paginate()` slices on the server; the browser never receives the full corpus. `total_pages = ceil(total/page_size)`; out-of-range page clamps to last page.

## 7. Sync / drift

`infra/opensearch/sync.py --check` compares PG vs index counts; drift >1% exits 2 (pages admin). `--full` bulk reindexes (idempotent by entity id). In DEMO_MODE, `--check` compares against the synthetic corpus and always passes without a server.

## 8. Verification

```bash
DEMO_MODE=true python -c "
import sys; sys.path.insert(0,'.')
from apps.api.src.services.search_service import search, suggest
import time
t=time.perf_counter(); items,meta=search('example.com'); dt=(time.perf_counter()-t)*1000
assert items and meta['total']>=1 and dt<400, (meta,dt)
assert len(suggest('exam'))<=8
print('OK', meta, f'{dt:.1f}ms')
"
```
