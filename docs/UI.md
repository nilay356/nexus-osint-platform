# NEXUS UI — Design System & Component Plan (ui_001)

> Stack: Next.js 14 App Router · React 18 · TypeScript strict · Tailwind CSS 3 + CSS vars.
> Aesthetic: premium minimal dense technical. No hacker imagery (no matrix rain, hoods, skulls).

## 1. Theme tokens (exact — ARCHITECTURE.md §2)

```css
:root {
  --bg: #07090D; --surface: #0D1117; --border: #1F2937;
  --primary: #B7FF3C; --secondary: #5EE7FF;
  --text: #F5F7FA; --muted: #8B949E;
}
```

- Source of truth: `apps/web/styles/globals.css` (`:root`) + `packages/config/tailwind.preset.ts` + `apps/web/lib/theme.ts`.
- Tailwind maps: `bg-bg, bg-surface, border-border, text-primary, text-secondary, text-text, text-muted`.
- Contrast: `primary #B7FF3C` on `bg #07090D` ≈ 15:1 (body-safe); `muted #8B949E` used only for secondary text on `surface` (≈ 5.5:1).
- Dark-only theme: `<html class="dark">`; no light-mode toggle in v1.

## 2. Routes (10 required + login)

| # | Route | File | Purpose |
|---|-------|------|---------|
| 1 | `/` | `apps/web/app/page.tsx` | Landing: hero, demo search, 3 cards |
| 2 | `/dashboard` | `app/dashboard/page.tsx` | Stats + recent entities |
| 3 | `/search` | `app/search/page.tsx` | `?q=` demo filtering + table |
| 4 | `/entities/[id]` | `app/entities/[id]/page.tsx` | Observations + relationships |
| 5 | `/investigations/[id]` | `app/investigations/[id]/page.tsx` | Linked entities + notes |
| 6 | `/graph` | `app/graph/page.tsx` | Static SVG placeholder (depth ≤ 3) |
| 7 | `/watchlists` | `app/watchlists/page.tsx` | Enabled/paused demo lists |
| 8 | `/settings` | `app/settings/page.tsx` | Profile + webhook form |
| 9 | `/admin` | `app/admin/page.tsx` | Audit-log placeholder (admin-only) |
| 10 | `/api-docs` | `app/api-docs/page.tsx` | API dashboard placeholder |
| + | `/login` | `app/login/page.tsx` | Demo sign-in form |

Global states: `app/loading.tsx` (skeleton + `role=status`), `app/error.tsx` (retry), `app/not-found.tsx` (404 → dashboard).

## 3. Components

- `packages/ui/src/`: `Button` (primary/secondary/ghost/danger + loading), `Card`, `Badge` (default/primary/secondary/danger/warn), `Field` (label+hint+error, `aria-invalid`), `Spinner`, `Empty`, `ErrorState`.
- `apps/web/components/`: `Shell` (skip link, sticky header, desktop+mobile nav, footer demo notice), `SearchForm` (client, `role=search`), `EntityTable` (caption, `scope=col`, empty state).
- `apps/web/lib/`: `theme.ts`, `demo-data.ts` (RFC5737/example.com only), `api-client.ts` (`NEXT_PUBLIC_API_BASE`, envelope-ready `apiFetch`).

## 4. Accessibility

- Every input has an associated `<label>` (`Field`, `SearchForm`, settings, notes, login).
- Skip-to-content link; `aria-current="page"` on active nav; `role=search`, `role=status/alert` on states; table captions + `scope=col`; `:focus-visible` primary outline; SVG has `role=img` + `aria-label`.

## 5. Responsive

- `max-w-6xl` shell; grids `sm:2 → lg:4` (dashboard), `md:2/3` (cards); mobile nav row under header; `overflow-x-auto` on tables.

## 6. Run & verify

```bash
cd apps/web
npm install
npm run build   # next build — all routes prerendered
npm run dev     # http://localhost:3000
```

## 7. Next steps for downstream web work

1. Wire `api-client.ts` to real `/api/v1` envelope + Zod schemas from `packages/contracts`.
2. Replace `EntityTable` demo filter with `GET /search` + pagination + sort.
3. Swap graph SVG for a canvas/SVG lib (cap 200 edges, depth ≤ 3).
4. Add auth (JWT httpOnly refresh), RBAC gating on `/admin`, polling notifications.
