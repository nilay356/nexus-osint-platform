# Graph (NEXUS)

Interactive entity-relationship view. Backend traversal lives in
`apps/api/src/services/graph_service.py`; routes in `apps/api/src/routers/graph.py`;
UI in `apps/web/app/graph/page.tsx` + `apps/web/components/graph/`.

## Vocabulary

Node types (canonical, lowercase): `email`, `username`, `domain`, `ip`, `url`,
`organization`, `source`.

Edge types (canonical, uppercase): `FOUND_ON`, `MENTIONED_BY`, `RESOLVES_TO`,
`HOSTED_ON`, `RELATED_TO`.

Legacy demo-corpus values (`person`, `social`, `breach`, `certificate`, `other`,
`points_to`, `affiliated`, `related`, …) are accepted on read/write and normalized
to the canonical vocabulary, because `apps/api/src/models/` is frozen.

## Traversal rules

- `GET /api/v1/entities/{id}/graph?depth=2` — BFS from root, `depth` must be 1..3.
- Cycle guard: visited-node set + per-edge-id dedupe (each edge emitted once).
- Caps: max 200 edges / 200 nodes; response `meta.truncated` signals clipping.
- `GET /api/v1/entities/{id}/timeline?limit=50` — chronological observations for the entity.
- `POST /api/v1/relationships` normalizes `relation_type` to canonical edge types; unknown types → 400.

## Frontend

- `GraphExplorer` (client): entity-id input, depth slider 1–3, reload; fetches graph + timeline, falls back to static demo data covering all 7 node / 5 edge types when the API is unreachable.
- `GraphSvg`: dependency-free SVG radial layout (no React Flow install needed); click selects, double-click re-roots; edge labels show canonical relation types.
- `Timeline`: chronological observation list sorted by `observed_at`.
