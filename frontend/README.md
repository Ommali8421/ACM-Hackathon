# TrustDB — Frontend

React 18 + TypeScript (strict) + Vite + Tailwind frontend for the **Intelligent Enterprise Data Trust & Autonomous Operations Platform**.

Covers all 5 integrated stages end to end against the live FastAPI backend:
1. **Discover** (`/catalog`, `/catalog/:assetId`) — searchable catalog, grid/table view, schema & governance details, metadata ingestion dialog.
2. **Connect** (`/` Command Center) — interactive `@xyflow/react` + dagre lineage graph with node states, failed-pipeline animations, depth focus, and shortest-path propagation highlighting.
3. **Observe** (Command Center Observe tab & Asset Detail Signals tab) — Freshness, Volume, Schema (added/missing diff), and Quality (null rate) cards with Recharts trend lines and estate-wide anomaly polling.
4. **Diagnose** (Command Center Diagnose tab) — ranked root-cause cards with evidence bullets, capped confidence (`≤95%`), always-visible amber uncertainty caveat, and clickable downstream blast radius.
5. **Review** (`/governance`, `/audit`) — purpose-aware trust gauge + 4 dimension bars + 3-way compare view, human-in-the-loop review queue (no default decision, required reviewer name & non-whitespace note), and filterable audit log.

## Quick Start

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

### Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | FastAPI API base URL (`/health` is fetched at origin root) |
| `VITE_USE_MOCKS` | `false` | Set `true` to run with MSW mocks instead of the live backend |

## Scripts

- `npm run dev` — start Vite dev server on `:5173`
- `npm run build` — strict TypeScript check + production build
- `npm run lint` — ESLint check (strict, no `any`)
- `npm run test` — run Vitest unit & MSW component tests
- `npm run test:e2e` — run Playwright flagship demo E2E (requires live backend on `:8000`)
- `npm run gen:api` — regenerate `src/api/schema.d.ts` from `../backend/docs/openapi.json`
