# PROGRESS.md — Phased Execution Tracker

## Execution Phases

### Step 1: Support Files, Steering, Scaffold & Frozen Contracts ✅ COMPLETE

- [x] `.kiro/steering/backend-rules.md` (Python 3.11+, Repository Pattern, Evidence & Uncertainty, Human-in-the-Loop Governance, Purpose-Aware Trust)
- [x] `AGENTS.md` (AI/developer onboarding, team boundaries, run/test commands)
- [x] `README.md` (Project overview, 5-stage workflow, team ownership matrix, local setup)
- [x] `PROGRESS.md` (This file — phased tracker with checkboxes and changelog)
- [x] `.env.example` & `.gitignore`
- [x] `backend/requirements.txt` & `backend/app/config.py` & `backend/app/main.py`
- [x] `backend/app/schemas/` (6 modules, 27 OpenAPI schemas): `asset.py`, `lineage.py`, `observability.py`, `incident.py`, `trust.py`, `governance.py`
- [x] `backend/app/repositories/base.py` (Abstract `BaseRepository` with 25 `async def` methods)
- [x] `backend/app/ml/interface.py` (4 pure-Python function signatures)
- [x] `backend/docs/DB_CONTRACT_FOR_NEEL.md` & `backend/docs/ML_CONTRACT_FOR_SUBRAV.md`

### Step 2: Seed Synthetic Estate, In-Memory Repository & Discover/Connect APIs ✅ COMPLETE

- [x] `backend/app/data/seed_estate.py` (5-asset synthetic enterprise data estate & lineage DAG)
- [x] `backend/app/repositories/memory.py` (`InMemoryRepository` with BFS traversal & `deepcopy` immutability)
- [x] `backend/app/dependencies.py` (DI with `STORAGE_BACKEND=memory` singleton, `sql` raises `NotImplementedError`)
- [x] `backend/app/main.py` lifespan seeding (`@asynccontextmanager`)
- [x] `backend/app/routers/catalog.py` (`GET /assets`, `GET /assets/{asset_id}`, `GET /assets/{asset_id}/signals`)
- [x] `backend/app/routers/lineage.py` (`GET /lineage`, `GET /lineage/{asset_id}` with `depth_upstream`/`depth_downstream`)

### Step 3: Observability, Incident Simulation & Purpose-Aware Trust APIs ✅ COMPLETE

- [x] `backend/app/ml/fallback_engine.py` (deterministic rule-based baseline engine)
- [x] `backend/app/services/incident_simulator.py` (`upstream_staleness`, `volume_drop`, `schema_drift`)
- [x] `backend/app/routers/observability.py` (`GET /api/v1/observability/anomalies`)
- [x] `backend/app/routers/incidents.py` (`POST /inject`, `GET /incidents`, `GET /{id}/diagnosis`, `POST /reset`)
- [x] `backend/app/routers/trust.py` (`GET /api/v1/trust/{asset_id}`, `GET /api/v1/trust/{asset_id}/compare`)

### Step 4: Governance Review & Audit APIs + Analytics Polish ✅ COMPLETE

- [x] `backend/app/routers/governance.py` (`GET /findings`, `GET /findings/{id}`, `POST /findings/{id}/review`, `GET /audit-log`)
- [x] Review validation (`422` on `decision="pending"` or blank/whitespace `reviewer_name`/`note`)
- [x] Governance → Trust feedback loop (`pending: -0.20`, `needs_review: -0.10`, `approved`/`rejected: 0.0`)
- [x] Findings always start `pending` (never auto-approved)

### Step 5: Stretch Goals, Tests, OpenAPI & Handoff Contracts ✅ COMPLETE

- [x] Rich audit-log filtering (`asset_id`, `action`, `actor`, `finding_id`, `limit`) — `backend/tests/test_audit_log_filtering.py` (5 tests)
- [x] Automated metadata ingestion (`POST /api/v1/assets/ingest`) with auto-generated `pending` PII & ownership findings — `backend/tests/test_metadata_ingestion.py` (10 tests)
- [x] `backend/app/data/sample_ingest_asset.json` & `backend/scripts/ingest_metadata.py`
- [x] Backend pytest suite: **49 tests** (`12` catalog/lineage + `8` incidents/trust + `14` governance/e2e + `5` audit log + `10` metadata ingest)
- [x] Exported OpenAPI 3.1 schema: `backend/docs/openapi.json` (**18 endpoints, 27 schemas**) via `backend/scripts/export_openapi.py`
- [x] `backend/scripts/demo_rehearsal.py` (5-stage flagship demo walkthrough)
- [x] `backend/docs/DB_CONTRACT_FOR_NEEL.md` synced with Neel's 13-table `ACM_Schema_2`

### Step 6: Subrav ML & Analytics Engine Integration ✅ COMPLETE (`312c9ce`)

- [x] Top-level `ML/` package created (`ML/__init__.py`, `ML/README.md`, `ML/requirements.txt`)
- [x] `ML/subrav_engine.py` implemented with pure Python + `numpy`, `pandas`, `scikit-learn`:
  - `detect_anomalies` (baseline thresholds, MAD z-score, schema rename check, zero-null policy, `IsolationForest`)
  - `rank_root_causes` (DAG BFS, causal-origin vs downstream-symptom scoring, pipeline failures, Pearson correlation, confidence `<= 0.95`, mandatory uncertainty note)
  - `propagate_downstream_impact` (shortest-path BFS, `direct`/`indirect_downstream`, dashboard/report `critical` escalation)
  - `evaluate_trust_for_purpose` (exponential freshness decay, purpose weights, incident multipliers, dynamic `lineage_provenance`)
- [x] Wired `backend/app/ml/engine.py` and `backend/app/ml/interface.py` to `ML.subrav_engine`
- [x] Added `ML/tests/conftest.py` and `ML/tests/test_ml_engine.py` (**6 tests**)
- [x] **Local env verified:** Installed `ML/requirements.txt` (`numpy`, `pandas`, `scikit-learn`) into `backend/.venv` — `55/55` Python tests passing (`49` backend + `6` ML), `demo_rehearsal.py` and `ingest_metadata.py` passed *(consider mirroring `ML/requirements.txt` in `backend/requirements.txt` for fresh setups)*

### Step 7: Documentation Reconciliation & PS2 Technical Note ✅ COMPLETE

- [x] Reconciled `README.md`, `PROGRESS.md`, `AGENTS.md`, `.kiro/steering/backend-rules.md` with pulled `main` and both PS2 PDFs
- [x] Reconciled `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md`, `DB_CONTRACT_FOR_NEEL.md`, and `ML_CONTRACT_FOR_SUBRAV.md` with exact code truth
- [x] Added complete 13-table PostgreSQL `ACM_Schema_2` ER diagram, column tables, `ALTER TABLE` SQL, and nullable FK reference to `README.md`
- [x] Added PS2 must-have technical note at `docs/TECHNICAL_NOTE.md`

### Step 8: 5-Stage React Frontend (`TrustDB`) Integration ✅ COMPLETE (`79dd24a`)

- [x] Added `frontend/` (53 files, React 18 + TypeScript strict + Vite 6 + Tailwind CSS + TanStack Query + Zustand)
- [x] **Discover:** `CatalogPage.tsx` (grid/table view, live trust badges), `AssetDetailPage.tsx`, `IngestDialog.tsx`
- [x] **Connect:** `LineageGraph.tsx` (`@xyflow/react` + `@dagrejs/dagre`, failed-pipeline animations, depth focus, propagation highlighting)
- [x] **Observe:** `ObservePanel.tsx` (Freshness, Volume, Schema diff, Null-rate cards + Recharts trend lines + anomaly polling)
- [x] **Diagnose:** `DiagnosePanel.tsx` (ranked root causes, evidence bullets, capped confidence `<= 95%`, always-visible uncertainty caveat, clickable downstream impact)
- [x] **Review:** `TrustPanel.tsx` & `TrustBadge.tsx` (purpose-aware gauge, 4 dimensions, 3-way compare), `GovernancePage.tsx` & `ReviewDialog.tsx` (no default decision, required name & non-whitespace note), `AuditLogPage.tsx`
- [x] **Controls & Offline Mode:** `ControlBar.tsx` (Simulate incident menu, Reset Estate confirmation, offline/active-incident banners), MSW mock handlers (`VITE_USE_MOCKS=true`), typed OpenAPI client (`src/api/schema.d.ts`)
- [x] **Tests:** `CatalogPage.test.tsx`, `GovernancePage.test.tsx` (Vitest + MSW), `e2e/flagship-demo.spec.ts` (Playwright 5-stage E2E)
- [x] Documented client-side gaps in `frontend/BACKEND_GAPS.md` *(gap #7 regarding stale `API_HANDOFF_FOR_AJIT_AND_NEEL.md` is now resolved)*

### Remaining Team Milestones

- [ ] **Urgent frontend fix (Ajit):** Root `.gitignore` line 13 (`lib/`) excluded `frontend/src/lib/` (`cn.ts`, `derive.ts`) from commit `79dd24a`, causing `npm run test` (Vitest) and `npm run build` (`tsc -b && vite build`) to fail. Scope `.gitignore` rule to Python root (e.g., `/lib/` or `!frontend/src/lib/`) and commit `frontend/src/lib/`.
- [ ] **Neel (Database):** Implement `SQLRepository` (`ACM_Schema_2`, 13 tables) & wire `STORAGE_BACKEND=sql` in `backend/app/dependencies.py`
- [ ] **Neel (DevOps):** Add Docker / `docker-compose.yml` for PostgreSQL + backend + frontend
- [ ] **Backend Polish:** Mirror `ML/requirements.txt` in `backend/requirements.txt` and optionally address `frontend/BACKEND_GAPS.md` items #1–#4 (e.g., `incident_id` FK on findings, explicit `response_model` on `/signals`, `/incidents/inject`, `/incidents/reset`, bulk trust endpoint)

---

## Team Integration Contracts Status

| Contract | Owner | Status | Location |
|----------|-------|--------|----------|
| **Database Schema & Repository** | Neel | 📝 Spec Ready | `backend/docs/DB_CONTRACT_FOR_NEEL.md`, `README.md` |
| **ML/Analytics Interface** | Subrav | ✅ Complete | `ML/`, `backend/app/ml/engine.py`, `backend/app/ml/interface.py`, `backend/docs/ML_CONTRACT_FOR_SUBRAV.md` |
| **Core Frontend (`TrustDB` UI)** | Ajit | ✅ Complete | `frontend/`, `frontend/README.md`, `frontend/BACKEND_GAPS.md` |
| **API Contracts (OpenAPI)** | Om / Ajit / Neel | ✅ Complete | `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md`, `backend/docs/openapi.json`, `/docs` |
| **PS2 Technical Note** | Team | ✅ Complete | `docs/TECHNICAL_NOTE.md` |

Legend:
- 📝 Spec Ready: Contract documented, awaiting implementation
- 🚧 In Progress: Actively being implemented
- ✅ Complete: Implemented and verified

---

## Session Changelog

### 2026-12-25 — Pulled `79dd24a`, Verified All Suites & Updated Docs

- ✅ Fast-forwarded `main` from `312c9ce` to `79dd24a` (53 new files in `frontend/`, zero conflicts with local doc edits).
- ✅ Installed `ML/requirements.txt` into `backend/.venv` and ran full Python verification: **`49/49` backend tests**, **`6/6` ML tests**, **`demo_rehearsal.py`** (baseline `0.968` → exec `0.288` / ML `0.468` / exploratory `0.682` → review → reset), and **`ingest_metadata.py`** all passed.
- ✅ Installed `frontend/` deps via `npm ci`: `npm run typecheck` (`0` errors) and `npm run lint` (`0` errors, `2` warnings) passed.
- ⚠️ **Found blocker in `79dd24a`:** Root `.gitignore` line 13 (`lib/`) excluded `frontend/src/lib/` (`@/lib/cn`, `@/lib/derive`) from the commit, causing `npm run test` (Vitest) and `npm run build` (`tsc -b && vite build`) to fail. Documented for Ajit.
- ✅ Updated `README.md`, `PROGRESS.md`, `AGENTS.md`, `docs/TECHNICAL_NOTE.md`, and `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md` with exact live results and tracked gaps.

### 2026-12-23 — Pulled `312c9ce`, Added DB Schema & Reconciled Docs

- ✅ Fast-forwarded local `main` from `bea36fa` to `312c9ce` (Subrav's `ML/` package integration).
- ✅ Audited all files and reconciled `README.md`, `PROGRESS.md`, `AGENTS.md`, `.kiro/steering/backend-rules.md`, and all 3 handoff docs in `backend/docs/` against actual code (`18` endpoints, `27` OpenAPI schemas, `25` `BaseRepository` abstract methods, `49` backend tests + `6` ML tests = `55` total).
- ✅ Added `docs/TECHNICAL_NOTE.md` fulfilling the PS2 "Brief technical note" must-have deliverable.
- ⚠️ Noted that `backend/.venv` currently lacks `numpy`, `pandas`, and `scikit-learn` (required by `ML/subrav_engine.py`, listed in `ML/requirements.txt` but not `backend/requirements.txt`), causing tests/demo imports to fail until installed.

### 2026-12-20 23:17 IST — Subrav ML Package Organized (`312c9ce`) & Implemented (`7725ba7`)

- ✅ Moved ML engine to top-level `ML/subrav_engine.py` and tests to `ML/tests/test_ml_engine.py` (6 tests).
- ✅ Added `ML/__init__.py`, `ML/README.md`, `ML/requirements.txt`, `ML/tests/conftest.py`.
- ✅ Updated `backend/app/ml/engine.py` and `backend/app/ml/interface.py` to act as thin adapters re-exporting `ML.subrav_engine`.
- ✅ Subrav reported `pytest` passing (55/55) and 5-stage `demo_rehearsal.py` passing in his environment.

### 2026-12-19 — Backend Steps 1–7 Complete (`41943c9`, `bea36fa`)

- ✅ Scaffolded FastAPI backend with Pydantic v2 contracts, `BaseRepository` (`25` async abstract methods), `InMemoryRepository`, 5-asset synthetic estate, incident simulator, 6 routers (`18` endpoints), OpenAPI export (`27` schemas), metadata ingestion (`POST /api/v1/assets/ingest`), rich audit-log filtering, `demo_rehearsal.py`, and `backend/docs/` contracts.
- ✅ Verified `49` backend tests and synced `DB_CONTRACT_FOR_NEEL.md` with Neel's 13-table `ACM_Schema_2`.
