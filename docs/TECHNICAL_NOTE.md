# Technical Note — Intelligent Enterprise Data Trust & Autonomous Operations Platform

**Event:** WCE ACM Hackathon 2027 — Problem Statement 2  
**Team:** Om Mali, Ajit Mangsulekar, Subrav Bhande, Neel  
**Source Documents:** `WCE_Hackathon_2027_PS2 (1).pdf`, `WCE Hackathon 2027 Problem Statement & Solution Overview.pdf`

> This document fulfills the PS2 **Must-Have** deliverable: *"Brief technical note: Data source and provenance, assumptions, metadata/lineage representation, anomaly logic, root-cause reasoning, trust dimensions, test scenario, results and limitations."*

---

## 1. Data Source & Provenance

The prototype uses a **responsibly generated synthetic enterprise data estate** defined in [`backend/app/data/seed_estate.py`](../backend/app/data/seed_estate.py), containing **5 connected assets** and **4 directed pipeline edges**:

| Asset ID | Type | Owner | Sensitivity | Pipeline Role |
|----------|------|-------|-------------|---------------|
| `raw_orders_db` | `table` | Core Commerce Engineering | `confidential` | Transactional source (`customer_email` PII) |
| `stg_order_events` | `table` | Data Platform Team | `internal` | Deduplicated staging layer (PII hashed) |
| `fact_daily_revenue` | `table` | Revenue Analytics Team | `internal` | Certified daily aggregated fact table |
| `exec_finance_dashboard` | `dashboard` | VP Finance & BI Team | `restricted` | Board-level financial reporting dashboard |
| `ml_churn_features` | `feature_table` | Applied ML Team | `internal` | Production ML churn feature table |

**Additional Ingestion Sample:** [`backend/app/data/sample_ingest_asset.json`](../backend/app/data/sample_ingest_asset.json) defines `analytics.marketing_attribution_mart` (owner `"TBD"`, columns `customer_email` & `customer_phone`, sensitivity `"internal"`, upstream edge from `fact_daily_revenue`) to demonstrate automated metadata ingestion with auto-generated `pending` PII classification and ownership-gap findings.

**Initial Seeded Findings (always `pending`):**
- `finding_pii_001` (`pii_classification`, `critical`) on `raw_orders_db`
- `finding_ownership_002` (`ownership_gap`, `warning`) on `ml_churn_features`

No external customer, production, or personal data is used.

---

## 2. Assumptions

- A single connected synthetic data estate (5 core assets) demonstrates the full 5-stage workflow (**Discover → Connect → Observe → Diagnose → Review**), matching PS2 constraints.
- Operational incidents are injected deterministically via `POST /api/v1/incidents/inject` rather than streamed from live enterprise orchestrators.
- Default runtime persistence uses `InMemoryRepository` (`STORAGE_BACKEND=memory`), resettable via `POST /api/v1/incidents/reset`. Relational persistence (`STORAGE_BACKEND=sql`) is specified via `BaseRepository` (`25` `async def` abstract methods) and Neel's 13-table `ACM_Schema_2` contract.
- Automated governance findings are strictly **recommendations**; no change is auto-approved.

---

## 3. Metadata & Lineage Representation

- **Schemas:** Strict Pydantic v2 models across 6 modules in `backend/app/schemas/` (`27` OpenAPI 3.1 schemas):
  - `asset.py`: `AssetSummary`, `AssetDetail`, `ColumnSchema`, `BusinessTerm`, `GovernanceRule`, `MetadataIngestRequest`, `MetadataIngestResponse`
  - `lineage.py`: `LineageNode`, `LineageEdge` (`pipeline_name`, `pipeline_schedule`, `last_run_status`, `last_run_at`), `LineageGraphResponse`
  - `observability.py`: `QualitySignalBaseline`, `QualitySignalObservation`, `AnomalyResult`
  - `incident.py`: `IncidentType`, `InjectIncidentRequest`, `ActiveIncident`, `RootCauseCandidate`, `ImpactedAsset`, `DiagnosisResponse`
  - `trust.py`: `IntendedUse`, `TrustDimensionScore`, `TrustAssessmentResponse`
  - `governance.py`: `FindingStatus`, `SuggestedFinding`, `GovernanceReviewRequest`, `GovernanceReviewRecord`, `AuditLogEntry`
- **Lineage DAG:**
  ```mermaid
  flowchart LR
      A["raw_orders_db (ingest_orders_cdc, */15m)"] --> B["stg_order_events (dbt_fact_daily_revenue, hourly)"]
      B --> C["fact_daily_revenue"]
      C --> D["exec_finance_dashboard (bi_exec_finance_refresh, hourly)"]
      C --> E["ml_churn_features (feast_churn_feature_pipeline, 6h)"]
  ```
- **Traversal:** `InMemoryRepository.get_lineage_graph()` performs configurable upstream and downstream BFS (`depth_upstream`, `depth_downstream`), while `get_full_lineage_graph()` returns the entire estate graph (`root_asset_id=""`).
- **SQL Mapping:** `backend/docs/DB_CONTRACT_FOR_NEEL.md` maps all 13 `ACM_Schema_2` tables (including vertical → horizontal pivots for `ASSET_BASELINES` and `OBSERVATIONS`, 5 required DDL additions, and 5 nullable foreign keys).

---

## 4. Anomaly Detection Logic (`ML/subrav_engine.py`)

`detect_anomalies(asset_id, baseline, recent_observations)` sorts observations chronologically by `observed_at`, compares the latest observation against baseline thresholds and prior history, and evaluates four signals:

1. **Freshness (`freshness`):** Flags `actual > expected_refresh_interval_minutes` (`critical` if `> 2x` expected or robust MAD z-score `>= 3.0`, else `warning`). Falls back to empirical median + MAD z-score (`>= 2.5`) when static SLA is absent and `>= 5` history points exist.
2. **Volume (`volume`):** Flags `row_count < 0.5 * min` (`critical`), `< min` (`warning`), or `> max` (`warning` if `> 1.5x max`, else `info`). Falls back to empirical MAD z-score (`|z| >= 3.0`) when bounds are omitted.
3. **Schema (`schema`):** Flags `schema_drift=True`, column count mismatches, **or column-name mismatches** (catches renames even if `schema_drift` flag is `False`) as `critical`, listing missing/unexpected columns.
4. **Quality / Null Rate (`quality`):** Flags `null_rate > expected_null_rate_max` (`critical` if zero-null policy violated or `> 2x` max, else `warning`).

When **any** anomaly is detected and `>= 6` observations exist, a multivariate `IsolationForest(n_estimators=50, contamination=0.15, random_state=42)` runs over standardized numeric signals (`freshness_lag_minutes`, `row_count`, `null_rate`) and appends the outlier score to the anomaly explanations.

*(A deterministic rule-based reference implementation also remains in `backend/app/ml/fallback_engine.py`.)*

---

## 5. Root-Cause Reasoning & Downstream Impact Propagation

### Root-Cause Ranking (`rank_root_causes`)
1. Collects all upstream ancestors via BFS from `target_asset_id` plus secondary downstream candidates up to 2 hops.
2. Runs `detect_anomalies` on every candidate node.
3. Combines transparent evidence scores (base `0.42`):
   - **Outgoing failed / warning pipelines:** `+0.28` / `+0.16`
   - **Incoming failed / warning pipelines:** `+0.10` / `+0.06`
   - **Anomaly severity & incident-type alignment:** up to `+0.32` (`upstream_staleness` → `freshness`, `volume_drop` → `volume`, `schema_drift` → `schema`)
   - **Cross-asset Pearson correlation:** `+0.08` when `>= 4` aligned observations yield `r >= 0.65`
   - **Causal origin vs symptom:** `+0.12` for earliest anomalous node in chain; `-0.06` if anomalous ancestors or failed incoming edges exist
   - **Proximity / direction:** small bonus for upstream/target (`+0.02` to `+0.06`), penalty for downstream-only (`-0.05 * hop_dist`)
4. Clamps confidence to **`[0.15, 0.95]`** (never `1.0`), caps evidence at 5 explicit strings, sorts descending by confidence, and attaches the mandatory `UNCERTAINTY_NOTE`:
   > *"This is a plausible evidence-supported explanation based on observed signals, pipeline execution history, and lineage topology, not definitive proof of causality."*

### Downstream Impact Propagation (`propagate_downstream_impact`)
- Shortest-path BFS from `target_asset_id` following outgoing lineage edges.
- Classifies `direct` (`1` hop) vs `indirect_downstream` (`2+` hops).
- Assigns severity: `dashboard`/`report` assets escalate to **`critical`**, hops `<= 2` receive `high`, hops `>= 3` receive `medium`.
- Includes the exact propagation path (`a -> b -> c`) in each explanation.

---

## 6. Trust Dimensions & Purpose-Aware Scoring

`evaluate_trust_for_purpose()` computes four transparent dimensions in `[0.0, 1.0]`:

- **`freshness`:** `1.0` if `actual <= expected`, else smooth exponential decay `exp(-0.9 * (actual - expected) / expected)` (`0.5` if missing).
- **`quality`:** Starts at `0.95`; penalized for null-rate breaches, schema drift/renames (capped at `0.20`), and volume drops (`< 0.5x min` capped at `0.30`, `< min` capped at `0.60`).
- **`lineage_provenance`:** `0.85` when healthy; degrades to `max(0.45, 0.85 - 0.10 * active_incidents_count)` during active incidents.
- **`governance_status`:** Ratio of compliant asset `governance_rules` (`1.0` if none), minus human-in-the-loop finding penalties computed in `backend/app/routers/trust.py` (`pending`: `-0.20`, `needs_review`: `-0.10`, `approved`/`rejected`: `0.00`), clamped to `[0.0, 1.0]`.

### Purpose-Aware Weights & Incident Multipliers

| Intended Use | Freshness | Quality | Lineage / Provenance | Governance | Incident Multiplier |
|--------------|-----------|---------|----------------------|------------|---------------------|
| `executive_financial_reporting` | 35% | 20% | 15% | 30% | `0.48` |
| `ml_model_training` | 20% | 40% | 25% | 15% | `0.65` |
| `internal_exploratory_analysis` | 20% | 30% | 30% | 20% | `0.97` |

When `active_incidents_count > 0`, the engine also computes `trust_score_before_incidents` using healthy hypothetical dimensions (`freshness=0.95`, `quality=0.95`, `lineage_provenance=0.85`, current `governance_status`) so users can compare healthy vs degraded states.

---

## 7. Test Scenarios & Verification Status

### Automated Test Suite (55 Tests Total)
- **Backend integration suite (`backend/tests/`, 49 tests):**
  - `test_catalog_and_lineage.py` (12): health, listing, search, type/owner/tag filters, detail, signals, 404s, full/subgraph lineage
  - `test_incidents_and_trust.py` (8): `upstream_staleness`, `volume_drop`, `schema_drift`, anomaly detection, purpose-aware differentiation (`exec < ML < exploratory`), active list, diagnosis retrieval, reset recovery
  - `test_governance_and_e2e.py` (14): finding filters, 404s, `422` validations (empty note/reviewer, `decision="pending"`), persistence for `approved`/`rejected`/`needs_review`, newest-first audit ordering, Governance → Trust feedback loop, asset audit filter
  - `test_audit_log_filtering.py` (5): `action`, `actor` (case-insensitive), `finding_id`, combined filters, `limit`
  - `test_metadata_ingestion.py` (10): create/update upsert, edges, baseline, PII & ownership findings, restricted-asset suppression, audit entry, reset cleanup, `sample_ingest_asset.json`
- **ML unit tests (`ML/tests/test_ml_engine.py`, 6 tests):** empty/healthy unsorted observations, MAD z-score + `IsolationForest`, schema rename & zero-null policy, upstream RCA tracing, multi-hop impact & dashboard escalation, purpose-aware trust differentiation & missing-baseline fallback.

### Flagship 5-Stage Demo Scenario (`backend/scripts/demo_rehearsal.py`)
1. **Discover:** Verify 5 cataloged assets and healthy trust baseline for `exec_finance_dashboard`.
2. **Connect:** Fetch full lineage graph (`5` nodes, `4` edges).
3. **Observe:** Inject `upstream_staleness` on `raw_orders_db` (210-min lag, `ingest_orders_cdc` marked `failed`) and query `/api/v1/observability/anomalies?anomalous_only=true`.
4. **Diagnose:** Inspect ranked RCA candidates (with evidence + uncertainty note), downstream impact including `exec_finance_dashboard` (`critical`), and side-by-side trust comparison (`GET /api/v1/trust/exec_finance_dashboard/compare`).
5. **Review:** Submit human review (`needs_review` with reviewer name & note) on the auto-created `pending` finding, inspect audit trail, then reset (`POST /api/v1/incidents/reset`).

### Frontend (`frontend/` — `TrustDB` 5-Stage React UI, commit `79dd24a`)
- Built with React 18, TypeScript (strict), Vite 6, Tailwind CSS, TanStack Query, Zustand, `@xyflow/react` + `@dagrejs/dagre`, Recharts, Sonner, and MSW mocks (`VITE_USE_MOCKS=true`).
- Routes: `/` (Command Center: interactive lineage DAG + Trust/Diagnose/Observe inspector), `/catalog`, `/catalog/:assetId`, `/governance`, `/audit`.
- Automated checks: `CatalogPage.test.tsx` and `GovernancePage.test.tsx` (Vitest + MSW), plus `e2e/flagship-demo.spec.ts` (Playwright end-to-end 5-stage demo).

### Live Verification Results (2026-12-25)
- **Backend pytest (`backend/tests/`):** `49 passed` in `0.44s` (1 Starlette/anyio deprecation warning).
- **ML pytest (`ML/tests/`):** `6 passed` in `1.32s`.
- **Total Python tests:** **`55/55` passed** after installing `ML/requirements.txt` into `backend/.venv`.
- **`demo_rehearsal.py`:** Passed all 5 stages (`exit 0`):
  - Healthy baseline (`exec_finance_dashboard`): **`0.968`** (Quality `0.95`, Freshness `1.00`)
  - After `upstream_staleness` on `raw_orders_db`: **4** anomalies detected, **3** RCA candidates (`raw_orders_db` rank #1 at `0.95`, `stg_order_events` rank #2 at `0.63`), **4** downstream impacted assets (`exec_finance_dashboard`: `critical`)
  - Purpose-aware degradation on `exec_finance_dashboard`:
    - `executive_financial_reporting`: **`0.288`** (↓ `68%` from `0.890`)
    - `ml_model_training`: **`0.468`** (↓ `48%` from `0.902`)
    - `internal_exploratory_analysis`: **`0.682`** (↓ `23%` from `0.890`)
  - Review (`needs_review`), audit trail (`5` entries), and reset (`0` active incidents, `2` pending findings) all succeeded.
- **`ingest_metadata.py`:** Passed (`exit 0`) — ingested `analytics.marketing_attribution_mart`, added `1` upstream edge, saved baseline, and auto-generated `2` `pending` findings (PII + ownership gap).
- **Frontend checks (`frontend/`):** `npm run typecheck` passed (`0` errors) and `npm run lint` passed (`0` errors, `2` warnings). **`npm run test` (Vitest) and `npm run build` (`tsc -b && vite build`) fail** because root `.gitignore` line 13 (`lib/`) excluded `frontend/src/lib/` (`cn.ts`, `derive.ts`) from commit `79dd24a`.

---

## 8. Known Limitations & Future Work

1. **Dependency Packaging:** `backend/requirements.txt` does not yet include `ML/requirements.txt` (`numpy`, `pandas`, `scikit-learn`); fresh backend setups must install both.
2. **Persistence:** Only `InMemoryRepository` is wired today; Neel's `SQLRepository` (`ACM_Schema_2`, 13 tables, Alembic migrations, Docker Compose) is spec-ready but not yet connected in `backend/app/dependencies.py`.
3. **Frontend Missing `src/lib/` & Backend-Integration Gaps (`frontend/BACKEND_GAPS.md`):** Root `.gitignore` line 13 (`lib/`) excluded `frontend/src/lib/` (`cn.ts`, `derive.ts`) from commit `79dd24a`, blocking `vitest` and `vite build` until `.gitignore` is scoped to `/lib/` or `!frontend/src/lib/` and Ajit pushes `frontend/src/lib/`. The UI also documents client-side workarounds for: missing `incident_id` FK on `SuggestedFinding`, missing explicit Pydantic `response_model`s on `/signals`, `/incidents/inject`, and `/incidents/reset`, no bulk trust endpoint for catalog cards, observation history capped at 10 points, and substring-only search. *(Gap #7 about stale `API_HANDOFF_FOR_AJIT_AND_NEEL.md` has been resolved.)*
4. **Incident Simulator Coupling:** `_simulate_*_incident()` methods in `backend/app/services/incident_simulator.py` mutate hardcoded estate assets (`raw_orders_db`, `stg_order_events`) rather than dynamically honoring arbitrary `target_asset_id`s.
5. **ID Generation Collision Risk:** `InMemoryRepository.inject_incident()` uses second-resolution UTC timestamps (`%Y%m%d_%H%M%S`), so two incidents injected in the same second overwrite each other.
6. **Live-Mode Demo Script:** `backend/scripts/demo_rehearsal.py --base-url ...` (`run_demo_with_httpx`) currently implements Stage 1 only; full 5-stage walkthrough runs in `TestClient` mode.
7. **Placeholder Trust Provenance Topology:** `lineage_provenance` uses a simple incident-count penalty (`0.85 - 0.10 * n`, floor `0.45`) rather than recursive upstream trust-score propagation.
8. **Natural-Language Discovery & Authentication:** Search is substring matching across metadata/business terms (not embeddings/LLM NL search), and reviewer identity is submitted directly rather than backed by RBAC/SSO.
9. **Observability History:** Seeded estate provides 2 observations per asset, so MAD z-score (`>= 3` history points) and `IsolationForest` (`>= 6` observations) only activate as additional observations accumulate (verified in `ML/tests/test_ml_engine.py`).
