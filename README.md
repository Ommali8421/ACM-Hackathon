# Intelligent Enterprise Data Trust & Autonomous Operations Platform

**WCE ACM Hackathon 2027 — Problem Statement 2**  
**Repository:** [https://github.com/Ommali8421/ACM-Hackathon.git](https://github.com/Ommali8421/ACM-Hackathon.git)  
**Reference Docs:**
- [`WCE_Hackathon_2027_PS2 (1).pdf`](./WCE_Hackathon_2027_PS2%20%281%29.pdf) — Official Problem Statement 2 specification
- [`WCE Hackathon 2027 Problem Statement & Solution Overview.pdf`](./WCE%20Hackathon%202027%20Problem%20Statement%20%26%20Solution%20Overview.pdf) — Team solution overview *(currently untracked locally)*
- [`docs/TECHNICAL_NOTE.md`](./docs/TECHNICAL_NOTE.md) — PS2 technical note (data provenance, logic, results, limitations)

---

## Project Overview

A unified **Enterprise Data Trust & Operations Control Plane** combining cataloging, pipeline observability, evidence-based root-cause analysis, downstream impact propagation, explainable purpose-aware trust scoring, and human-in-the-loop governance inside one continuous 5-stage workflow:

**Discover → Connect → Observe → Diagnose → Review**

| Stage | What It Answers | How This Platform Delivers It |
|-------|----------------|-------------------------------|
| **1. Discover** | What is this data and who owns it? | Searchable catalog of 5 connected enterprise assets with schemas, business terms, owners, tags, governance rules, and automated metadata ingestion (`POST /api/v1/assets/ingest`). |
| **2. Connect** | How do upstream sources feed downstream reports? | Directed lineage DAG (`raw_orders_db` → `stg_order_events` → `fact_daily_revenue` → `exec_finance_dashboard` & `ml_churn_features`) with pipeline names, schedules, run statuses, and configurable upstream/downstream BFS traversal. |
| **3. Observe** | What broke compared to normal behavior? | Multi-signal quality monitoring (freshness lag, row-count volume, schema drift / column renames, null rate) with baseline checks, robust MAD z-scores, `IsolationForest` outlier scoring (`>= 6` observations), and deterministic incident injection + reset. |
| **4. Diagnose** | Where did the problem likely start and what else is affected? | Evidence-based causal-graph root-cause ranker (pipeline failures, anomaly alignment, cross-asset Pearson correlation, causal-origin vs downstream-symptom scoring, capped confidence `<= 0.95`, mandatory uncertainty note) plus shortest-path downstream blast-radius propagation. |
| **5. Review** | Can we trust this for our use case, and who signed off? | Explainable 4-dimension trust scoring (`freshness`, `quality`, `lineage_provenance`, `governance_status`) parameterized by `intended_use`, coupled to mandatory human review (`approved` / `rejected` / `needs_review` with non-empty note & reviewer name) and a filterable audit trail. |

---

## Current Status

| Component | Owner | Responsibility | Status |
|-----------|-------|----------------|--------|
| **Backend & Data Architecture** | **Om Mali** | FastAPI APIs (`18` endpoints, `27` schemas), `BaseRepository` (`25` async abstract methods), `InMemoryRepository`, incident simulator, metadata ingestion, audit filtering, handoff docs (`backend/`) | ✅ **Complete** |
| **ML & Decision Intelligence** | **Subrav Bhande** | Pure-Python + `numpy`/`pandas`/`scikit-learn` statistical anomaly detection, causal-graph RCA ranking, impact propagation, purpose-aware trust engine (`ML/subrav_engine.py`, `ML/tests/`) | ✅ **Complete** *(wired into `backend/app/ml/`)* |
| **Core Frontend (`TrustDB` UI)** | **Ajit Mangsulekar** | 5-stage React 18 + TypeScript + Vite + Tailwind UI (`frontend/`): Command Center, Catalog & Asset Detail, `@xyflow/react` + dagre Lineage Graph, Recharts Observe/Diagnose Panels, Trust & Governance Review UI, Filterable Audit Log, MSW mocks, Vitest & Playwright E2E | ✅ **Complete** *(`79dd24a`)* |
| **Database & Schema** | **Neel** | `SQLRepository` + PostgreSQL (`ACM_Schema_2`, 13 tables with 5 column additions & 5 nullable FKs), `STORAGE_BACKEND=sql` wiring | 📝 Spec Ready (`backend/docs/DB_CONTRACT_FOR_NEEL.md`) |
| **DevOps & Deployment** | **Neel** | Docker Compose, PostgreSQL/deployment setup, environment config | 📝 Spec Ready |

> **Verified status (2026-12-25):** `18` OpenAPI 3.1 endpoints, `27` Pydantic schemas, `25` `BaseRepository` abstract methods, **`55/55` Python tests passing** (`49` backend + `6` ML), `demo_rehearsal.py` and `ingest_metadata.py` passing. **Frontend note:** `npm run typecheck` and `npm run lint` pass, but `frontend/src/lib/` (`cn.ts`, `derive.ts`) was excluded by root `.gitignore` line 13 (`lib/`) in commit `79dd24a`, so `vitest` and `vite build` fail until Ajit commits `frontend/src/lib/` (and `.gitignore` is scoped to `/lib/`).
>
> **Important local setup note:** Since commit `312c9ce`, `backend/app/ml/engine.py` imports `ML/subrav_engine.py`, which requires **`numpy`**, **`pandas`**, and **`scikit-learn`** from `ML/requirements.txt`. Install both `backend/requirements.txt` and `ML/requirements.txt` into your backend virtual environment before running the server or tests.

---

## Quick Start — Run Locally

### Prerequisites

- Python 3.11+
- Git

### Installation (Windows PowerShell)

```powershell
# 1. Clone repository
git clone https://github.com/Ommali8421/ACM-Hackathon.git
cd ACM-Hackathon

# 2. Create and activate virtual environment inside backend/
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install backend AND ML dependencies (required since ML/ integration)
pip install -r requirements.txt -r ..\ML\requirements.txt

# 4. Copy environment template
cp ..\.env.example ..\.env

# 5. Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

### Installation (macOS / Linux Bash)

```bash
# 1. Clone repository
git clone https://github.com/Ommali8421/ACM-Hackathon.git
cd ACM-Hackathon

# 2. Create and activate virtual environment inside backend/
cd backend
python3 -m venv .venv
source .venv/bin/activate

# 3. Install backend AND ML dependencies (required since ML/ integration)
pip install -r requirements.txt -r ../ML/requirements.txt

# 4. Copy environment template
cp ../.env.example ../.env

# 5. Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

### Direct Links (when backend & frontend are running)

- **Frontend (`TrustDB` UI):** http://localhost:5173
- **Interactive Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health

### Run the Frontend (`frontend/` — React 18 + TypeScript + Vite)

```powershell
# In a second terminal from repo root
cd frontend
cp .env.example .env
npm install
npm run dev
```

- Set `VITE_USE_MOCKS=true` in `frontend/.env` to run with MSW mocks without the backend.
- Routes: `/` (Command Center), `/catalog`, `/catalog/:assetId`, `/governance`, `/audit`.

### Verification Commands

```powershell
# Backend integration test suite (49 tests) from backend/
cd backend
.\.venv\Scripts\python.exe -m pytest tests -v

# Standalone ML unit tests (6 tests) from repo root
cd ..
.\backend\.venv\Scripts\python.exe -m pytest ML/tests -v

# 5-stage flagship demo rehearsal (TestClient mode) from backend/
cd backend
.\.venv\Scripts\python.exe -u scripts/demo_rehearsal.py

# Ingest sample asset (analytics.marketing_attribution_mart)
.\.venv\Scripts\python.exe -u scripts/ingest_metadata.py

# Re-export OpenAPI 3.1 schema to backend/docs/openapi.json
.\.venv\Scripts\python.exe scripts/export_openapi.py

# Frontend checks (from frontend/)
cd ..\frontend
npm run typecheck
npm run lint
npm run test          # Vitest + MSW component tests
npm run build         # Production build
npm run test:e2e      # Playwright flagship demo E2E (requires live backend on :8000)
npm run gen:api       # Regenerate src/api/schema.d.ts from backend/docs/openapi.json
```

---

## API Endpoints Overview (18 Endpoints)

| Stage | Method | Endpoint | Purpose |
|-------|--------|----------|---------|
| **Health** | `GET` | `/health` | Health check (`status`, `timestamp`, `environment`, `storage_backend`) |
| **Discover (Catalog)** | `GET` | `/api/v1/assets` | List assets (`?q=`, `?asset_type=`, `?owner=`, `?tag=`) |
| | `GET` | `/api/v1/assets/{asset_id}` | Get asset detail (columns, business terms, governance rules, sensitivity) |
| | `GET` | `/api/v1/assets/{asset_id}/signals` | Get baseline + recent observations (last 10) |
| | `POST` | `/api/v1/assets/ingest` | Upsert asset metadata, optional lineage edges & baseline; auto-generates `pending` PII / ownership findings |
| **Connect (Lineage)** | `GET` | `/api/v1/lineage` | Full estate lineage graph (`root_asset_id: ""`) |
| | `GET` | `/api/v1/lineage/{asset_id}` | Asset-centric BFS subgraph (`?depth_upstream=2`, `?depth_downstream=2`) |
| **Observe (Observability)** | `GET` | `/api/v1/observability/anomalies` | Detect anomalies (`?asset_id=`, `?anomalous_only=false`) |
| **Diagnose (Incidents & RCA)** | `POST` | `/api/v1/incidents/inject` | Inject deterministic incident (`incident_type`, `target_asset_id`, `description`) |
| | `GET` | `/api/v1/incidents` | List active incidents |
| | `GET` | `/api/v1/incidents/{incident_id}/diagnosis` | Retrieve stored RCA diagnosis & downstream impact |
| | `POST` | `/api/v1/incidents/reset` | Clear incidents and re-seed healthy baseline estate |
| **Trust Assessment** | `GET` | `/api/v1/trust/{asset_id}` | Purpose-aware trust score (`?intended_use=...`) |
| | `GET` | `/api/v1/trust/{asset_id}/compare` | Compare trust across all 3 intended uses side-by-side |
| **Review (Governance & Audit)** | `GET` | `/api/v1/governance/findings` | List findings (`?asset_id=`, `?status=`, `?finding_type=`) |
| | `GET` | `/api/v1/governance/findings/{finding_id}` | Get finding detail |
| | `POST` | `/api/v1/governance/findings/{finding_id}/review` | Submit human review (`decision`: `approved`/`rejected`/`needs_review`, `reviewer_name`, `note`) |
| | `GET` | `/api/v1/governance/audit-log` | Newest-first audit trail (`?asset_id=`, `?action=`, `?actor=`, `?finding_id=`, `?limit=100`) |

---

## Core Design Guardrails (Non-Negotiable PS2 Rules)

### 1. Evidence & Uncertainty First
Every `RootCauseCandidate` includes explicit evidence items (up to 5: failed/warning pipelines, anomaly signals, cross-asset correlations), a `plausibility_rank`, a capped `confidence_score` (`<= 0.95`, never `1.0`), and a mandatory `uncertainty_note`:
> *"This is a plausible evidence-supported explanation based on observed signals, pipeline execution history, and lineage topology, not definitive proof of causality."*

### 2. Human-in-the-Loop Governance
- All generated findings (seeded, incident-triggered, or metadata-ingestion PII/ownership findings) **always start as `pending`**.
- `POST /api/v1/governance/findings/{finding_id}/review` rejects `decision="pending"` and blank/whitespace `reviewer_name` or `note` with **`422 Unprocessable Entity`**.
- Every action writes an entry to the filterable audit trail.
- Governance → Trust feedback loop in `backend/app/routers/trust.py`:
  - `pending`: `-0.20` on `governance_status`
  - `needs_review`: `-0.10` on `governance_status`
  - `approved` / `rejected`: `0.00` (resolved by human decision)

### 3. Purpose-Aware Trust (`ML/subrav_engine.py`)
Trust exposes 4 dimensions (`freshness`, `quality`, `lineage_provenance`, `governance_status`) weighted by `intended_use`, plus incident multipliers when `active_incidents_count > 0` and `trust_score_before_incidents` for comparison:

| Intended Use | Freshness | Quality | Lineage / Provenance | Governance | Incident Multiplier |
|--------------|-----------|---------|----------------------|------------|---------------------|
| `executive_financial_reporting` | 35% | 20% | 15% | 30% | `0.48` |
| `ml_model_training` | 20% | 40% | 25% | 15% | `0.65` |
| `internal_exploratory_analysis` | 20% | 30% | 30% | 20% | `0.97` |

*(During an active incident, `lineage_provenance` also degrades from `0.85` down to `max(0.45, 0.85 - 0.10 * active_incidents_count)`.)*

---

## Complete Database Schema (PostgreSQL — `ACM_Schema_2`)

The runtime default is `STORAGE_BACKEND=memory` (`InMemoryRepository`). For relational persistence (`STORAGE_BACKEND=sql`), the canonical target schema is **Neel's 13-table PostgreSQL `ACM_Schema_2`** (full mapping guide in [`backend/docs/DB_CONTRACT_FOR_NEEL.md`](./backend/docs/DB_CONTRACT_FOR_NEEL.md)). All internal primary keys are `UUID`; the API exposes the business key `ASSETS.asset_key` as `asset_id`.

### Entity-Relationship Diagram (All 13 Tables)

```mermaid
erDiagram
    ASSETS ||--o{ LINEAGE_EDGES : "upstream_asset_id"
    ASSETS ||--o{ LINEAGE_EDGES : "downstream_asset_id"
    ASSETS ||--o{ ASSET_BASELINES : "asset_id"
    ASSETS ||--o{ OBSERVATIONS : "asset_id"
    ASSETS ||--o{ INCIDENTS : "target_asset_id"
    ASSETS ||--o{ INCIDENT_ASSETS : "asset_id"
    ASSETS ||--o{ ROOT_CAUSE_CANDIDATES : "candidate_asset_id"
    ASSETS ||--o{ TRUST_ASSESSMENTS : "asset_id"
    ASSETS ||--o{ GOVERNANCE_FINDINGS : "asset_id"
    ASSETS ||--o{ AUDIT_LOGS : "asset_id (nullable)"
    ASSETS ||--o{ PIPELINE_RUN_ASSETS : "asset_id"
    PIPELINE_RUNS ||--o{ PIPELINE_RUN_ASSETS : "pipeline_run_id"
    PIPELINE_RUNS ||--o{ ROOT_CAUSE_CANDIDATES : "pipeline_run_id (nullable)"
    INCIDENTS ||--o{ OBSERVATIONS : "incident_id (nullable)"
    INCIDENTS ||--o{ ROOT_CAUSE_CANDIDATES : "incident_id"
    INCIDENTS ||--o{ INCIDENT_ASSETS : "incident_id"
    INCIDENTS ||--o{ TRUST_ASSESSMENTS : "incident_id (nullable)"
    INCIDENTS ||--o{ GOVERNANCE_FINDINGS : "incident_id (nullable)"
    GOVERNANCE_FINDINGS ||--o{ GOVERNANCE_REVIEWS : "finding_id"
    GOVERNANCE_FINDINGS ||--o{ AUDIT_LOGS : "finding_id (nullable)"
    GOVERNANCE_REVIEWS ||--o{ AUDIT_LOGS : "review_id (nullable)"

    ASSETS {
        uuid id PK
        varchar asset_key UK
        varchar name
        varchar asset_type
        varchar owner
        text description
        jsonb business_terms
        jsonb technical_schema
        jsonb tags
        jsonb governance_rules
        varchar governance_status
        varchar sensitivity_level
        timestamptz created_at
        timestamptz updated_at
    }
    PIPELINE_RUNS {
        uuid id PK
        varchar pipeline_name
        varchar status
        integer rows_written
        text error_message
        timestamptz run_at
    }
    PIPELINE_RUN_ASSETS {
        uuid pipeline_run_id FK
        uuid asset_id FK
    }
    LINEAGE_EDGES {
        uuid id PK
        uuid upstream_asset_id FK
        uuid downstream_asset_id FK
        varchar pipeline_name
        varchar pipeline_schedule
        timestamptz created_at
    }
    ASSET_BASELINES {
        uuid id PK
        uuid asset_id FK
        varchar metric_type
        jsonb baseline_value
        decimal tolerance_pct
        timestamptz recorded_at
    }
    OBSERVATIONS {
        uuid id PK
        uuid asset_id FK
        uuid incident_id FK
        varchar signal_type
        jsonb observed_value
        jsonb baseline_value
        decimal deviation_pct
        boolean is_anomaly
        varchar severity
        timestamptz observed_at
    }
    INCIDENTS {
        uuid id PK
        varchar incident_type
        uuid target_asset_id FK
        varchar status
        text description
        timestamptz injected_at
        timestamptz detected_at
        timestamptz resolved_at
    }
    ROOT_CAUSE_CANDIDATES {
        uuid id PK
        uuid incident_id FK
        uuid candidate_asset_id FK
        uuid pipeline_run_id FK
        integer rank
        decimal confidence
        jsonb evidence
        text uncertainty_note
    }
    INCIDENT_ASSETS {
        uuid id PK
        uuid incident_id FK
        uuid asset_id FK
        varchar impact_type
        varchar impact_severity
        integer hop_distance
    }
    TRUST_ASSESSMENTS {
        uuid id PK
        uuid asset_id FK
        uuid incident_id FK
        varchar intended_use
        decimal trust_score
        varchar trust_status
        jsonb dimensions
        boolean is_pre_incident
        timestamptz assessed_at
    }
    GOVERNANCE_FINDINGS {
        uuid id PK
        uuid asset_id FK
        uuid incident_id FK
        varchar finding_type
        varchar title
        text description
        varchar severity
        text recommendation
        decimal confidence
        jsonb evidence
        varchar status
        timestamptz created_at
    }
    GOVERNANCE_REVIEWS {
        uuid id PK
        uuid finding_id FK
        varchar reviewer
        varchar decision
        text note
        timestamptz reviewed_at
    }
    AUDIT_LOGS {
        uuid id PK
        uuid review_id FK
        varchar action
        varchar actor
        uuid asset_id FK
        uuid finding_id FK
        jsonb details
        timestamptz created_at
    }
```

### Table-by-Table Column Reference (13 Tables)

#### 1. `ASSETS` → `AssetDetail` / `AssetSummary`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal SQL PK only (not exposed in API) |
| `asset_key` | `VARCHAR(255) UNIQUE NOT NULL` *(addition)* | `asset_id` — primary business identifier (e.g., `raw_orders_db`) |
| `name` | `VARCHAR` | `display_name` |
| `asset_type` | `VARCHAR` | `table`, `view`, `file`, `stream`, `dashboard`, `feature_table` |
| `owner` | `VARCHAR` | Team or individual owner |
| `description` | `TEXT NULL` | Asset description |
| `business_terms` | `JSONB` *(renamed from `business_term`)* | `list[BusinessTerm]` |
| `technical_schema` | `JSONB` | `schema_columns: list[ColumnSchema]` |
| `tags` | `JSONB DEFAULT '[]'` *(addition)* | `list[str]` classification tags |
| `governance_rules` | `JSONB DEFAULT '[]'` *(addition)* | `list[GovernanceRule]` |
| `governance_status` | `VARCHAR` | Derived from pending findings count |
| `sensitivity_level` | `VARCHAR(50)` *(addition)* | `public`, `internal`, `confidential`, `restricted` |
| `created_at` | `TIMESTAMPTZ` | UTC timestamp |
| `updated_at` | `TIMESTAMPTZ` | UTC timestamp |

#### 2. `PIPELINE_RUNS` → `LineageEdge.last_run_status` / `last_run_at`
| Column | Type / Constraint | Notes |
|--------|-------------------|-------|
| `id` | `UUID PK` | Internal PK |
| `pipeline_name` | `VARCHAR` | Join key to `LINEAGE_EDGES.pipeline_name` |
| `status` | `VARCHAR` | `success`, `failed`, `warning`, `running` (via `LATERAL` join) |
| `rows_written` | `INTEGER` | Future extension (not mapped yet) |
| `error_message` | `TEXT` | Future extension (not mapped yet) |
| `run_at` | `TIMESTAMPTZ` | Latest run timestamp (via `LATERAL` join) |

#### 3. `INCIDENTS` → `ActiveIncident`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK |
| `incident_type` | `VARCHAR` | `upstream_staleness`, `volume_drop`, `schema_drift` |
| `target_asset_id` | `UUID FK → ASSETS(id) NOT NULL` *(addition)* | Joined to return `ASSETS.asset_key` |
| `status` | `VARCHAR` | `active` ↔ `is_active=True`, `resolved` ↔ `False` |
| `description` | `TEXT` | Human-readable incident description |
| `injected_at` | `TIMESTAMPTZ` | UTC injection timestamp |
| `detected_at` | `TIMESTAMPTZ` | Not mapped in current API (`injected_at` used) |
| `resolved_at` | `TIMESTAMPTZ NULL` | `is_active = (resolved_at IS NULL)` |

#### 4. `LINEAGE_EDGES` → `LineageEdge`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK |
| `upstream_asset_id` | `UUID FK → ASSETS(id)` | `from_asset_id` (via `asset_key`) |
| `downstream_asset_id` | `UUID FK → ASSETS(id)` | `to_asset_id` (via `asset_key`) |
| `pipeline_name` | `VARCHAR` | ETL/pipeline job name |
| `pipeline_schedule` | `VARCHAR(100)` *(addition)* | Cron expression (e.g., `0 2 * * *`) |
| `created_at` | `TIMESTAMPTZ` | Audit timestamp |

**Unique Constraint:** `(upstream_asset_id, downstream_asset_id)`  
**Derived Columns:** `last_run_status` and `last_run_at` come from a `LEFT JOIN LATERAL` to the latest matching row in `PIPELINE_RUNS` on `pipeline_name`:
```sql
SELECT le.*,
       pr.status AS last_run_status,
       pr.run_at AS last_run_at
FROM LINEAGE_EDGES le
LEFT JOIN LATERAL (
    SELECT status, run_at
    FROM PIPELINE_RUNS
    WHERE pipeline_name = le.pipeline_name
    ORDER BY run_at DESC
    LIMIT 1
) pr ON true;
```

#### 5. `ASSET_BASELINES` → `QualitySignalBaseline` *(vertical → horizontal pivot)*
| Column | Type / Constraint | Notes |
|--------|-------------------|-------|
| `id` | `UUID PK` | Internal PK *(note: deduplicate `id PK` row in ER diagram)* |
| `asset_id` | `UUID FK → ASSETS(id)` | Parent asset |
| `metric_type` | `VARCHAR` | `freshness`, `row_count`, `column_count`, `null_rate`, `column_names` |
| `baseline_value` | `JSONB` | Metric-specific object (pivoted into horizontal Pydantic fields) |
| `tolerance_pct` | `DECIMAL` | Acceptable deviation percentage |
| `recorded_at` | `TIMESTAMPTZ` | UTC timestamp |

#### 6. `OBSERVATIONS` → `QualitySignalObservation` *(vertical → horizontal pivot)*
| Column | Type / Constraint | Notes |
|--------|-------------------|-------|
| `id` | `UUID PK` | Internal PK |
| `asset_id` | `UUID FK → ASSETS(id)` | Parent asset |
| `incident_id` | `UUID FK → INCIDENTS(id) NULL` *(0..1)* | Nullable — baseline observations exist without incidents |
| `signal_type` | `VARCHAR` | `freshness`, `row_count`, `schema_drift`, `null_rate` |
| `observed_value` | `JSONB` | Pivoted into `freshness_lag_minutes`, `row_count`, etc. |
| `baseline_value` | `JSONB` | Snapshot (API fetches baseline separately) |
| `deviation_pct` | `DECIMAL` | Computed by ML engine |
| `is_anomaly` | `BOOLEAN` | Computed by ML engine |
| `severity` | `VARCHAR` | Computed by ML engine |
| `observed_at` | `TIMESTAMPTZ` | UTC timestamp |

#### 7. `PIPELINE_RUN_ASSETS` *(join table — future extension)*
Links `PIPELINE_RUNS` and `ASSETS` for detailed per-run lineage tracking. Not currently mapped by the FastAPI API.

#### 8. `ROOT_CAUSE_CANDIDATES` → `RootCauseCandidate`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK *(note: deduplicate `id PK` row in ER diagram)* |
| `incident_id` | `UUID FK → INCIDENTS(id)` | Grouped under `DiagnosisResponse.incident_id` |
| `candidate_asset_id` | `UUID FK → ASSETS(id)` | `asset_id` (via `asset_key`) |
| `pipeline_run_id` | `UUID FK → PIPELINE_RUNS(id) NULL` *(0..1)* | Nullable — staleness candidates may have no specific run |
| `rank` | `INTEGER` | `plausibility_rank` (`1` = most plausible) |
| `confidence` | `DECIMAL` | `confidence_score` (`0.0–0.95`) |
| `evidence` | `JSONB` | `list[str]` explicit evidence items |
| `uncertainty_note` | `TEXT` | Mandatory non-definitive disclaimer |

#### 9. `INCIDENT_ASSETS` → `ImpactedAsset`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK |
| `incident_id` | `UUID FK → INCIDENTS(id)` | Grouped under `DiagnosisResponse.incident_id` |
| `asset_id` | `UUID FK → ASSETS(id)` | `asset_id` (via `asset_key`) |
| `impact_type` | `VARCHAR` | `direct`, `indirect_downstream` (or `upstream`) |
| `impact_severity` | `VARCHAR` | Future extension (`low`/`medium`/`high`/`critical`) |
| `hop_distance` | `INTEGER` | Future extension |

#### 10. `TRUST_ASSESSMENTS` → `TrustAssessmentResponse` *(optional audit trail)*
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK |
| `asset_id` | `UUID FK → ASSETS(id)` | `asset_id` (via `asset_key`) |
| `incident_id` | `UUID FK → INCIDENTS(id) NULL` *(0..1)* | Nullable — pre-incident assessments have no incident |
| `intended_use` | `VARCHAR` | `executive_financial_reporting`, `ml_model_training`, `internal_exploratory_analysis` |
| `trust_score` | `DECIMAL` | `0.0–1.0` |
| `trust_status` | `VARCHAR` | Derived (`< 0.5` degraded, `>= 0.5` healthy) |
| `dimensions` | `JSONB` | `TrustDimensionScore` (4 dimensions) |
| `is_pre_incident` | `BOOLEAN` | `True` when `incident_id IS NULL` |
| `assessed_at` | `TIMESTAMPTZ` | UTC timestamp |

*(Trust is currently computed on the fly by `ML/subrav_engine.py` via `GET /api/v1/trust/{asset_id}`; storing rows here is optional for history.)*

#### 11. `GOVERNANCE_FINDINGS` → `SuggestedFinding`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK |
| `asset_id` | `UUID FK → ASSETS(id)` | `asset_id` (via `asset_key`) |
| `incident_id` | `UUID FK → INCIDENTS(id) NULL` *(0..1)* | Nullable — findings can exist independently (e.g., PII/ownership) |
| `finding_type` | `VARCHAR` | `quality_alert`, `ownership_gap`, `pii_classification`, `semantic_tag` |
| `title` | `VARCHAR(500) NOT NULL` *(addition)* | Short finding title |
| `description` | `TEXT NOT NULL` *(addition)* | Detailed finding description |
| `severity` | `VARCHAR(50) NOT NULL` *(addition)* | `info`, `warning`, `critical` |
| `recommendation` | `TEXT` | `suggested_action` |
| `confidence` | `DECIMAL` | Future ML confidence score |
| `evidence` | `JSONB` | Future evidence linking |
| `status` | `VARCHAR` | `pending` (initial), `approved`, `rejected`, `needs_review` |
| `created_at` | `TIMESTAMPTZ` | `detected_at` |

#### 12. `GOVERNANCE_REVIEWS` → embedded latest review in `SuggestedFinding`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK |
| `finding_id` | `UUID FK → GOVERNANCE_FINDINGS(id)` | Joined (latest row) onto `SuggestedFinding` |
| `reviewer` | `VARCHAR` | `reviewed_by` |
| `decision` | `VARCHAR` | Also updates `GOVERNANCE_FINDINGS.status` |
| `note` | `TEXT` | `review_note` |
| `reviewed_at` | `TIMESTAMPTZ` | `reviewed_at` |

#### 13. `AUDIT_LOGS` → `AuditLogEntry`
| Column | Type / Constraint | Pydantic Mapping / Notes |
|--------|-------------------|--------------------------|
| `id` | `UUID PK` | Internal PK (API `entry_id` can use `'audit_' + id`) |
| `review_id` | `UUID FK → GOVERNANCE_REVIEWS(id) NULL` *(0..1)* | Nullable — non-review actions have no review |
| `action` | `VARCHAR` | `finding_created`, `finding_reviewed`, `incident_injected`, `asset_ingested` |
| `actor` | `VARCHAR(255) NOT NULL` *(addition)* | Human or system actor |
| `asset_id` | `UUID FK → ASSETS(id) NULL` *(0..1, addition)* | Joined to return `ASSETS.asset_key` |
| `finding_id` | `UUID FK → GOVERNANCE_FINDINGS(id) NULL` *(0..1, addition)* | Joined to `GOVERNANCE_FINDINGS` |
| `details` | `JSONB` | Stored as JSON / returned as plain text |
| `created_at` | `TIMESTAMPTZ` | `timestamp` |

### Required DDL Additions to `ACM_Schema_2` (5 Total)

```sql
-- 1. ASSETS
ALTER TABLE ASSETS ADD COLUMN asset_key VARCHAR(255) UNIQUE NOT NULL;
ALTER TABLE ASSETS ADD COLUMN tags JSONB DEFAULT '[]';
ALTER TABLE ASSETS ADD COLUMN governance_rules JSONB DEFAULT '[]';
ALTER TABLE ASSETS ADD COLUMN sensitivity_level VARCHAR(50);
ALTER TABLE ASSETS RENAME COLUMN business_term TO business_terms;
ALTER TABLE ASSETS ALTER COLUMN business_terms TYPE JSONB USING business_terms::jsonb;

-- 2. INCIDENTS
ALTER TABLE INCIDENTS ADD COLUMN target_asset_id UUID REFERENCES ASSETS(id) NOT NULL;

-- 3. AUDIT_LOGS
ALTER TABLE AUDIT_LOGS ADD COLUMN actor VARCHAR(255) NOT NULL;
ALTER TABLE AUDIT_LOGS ADD COLUMN asset_id UUID REFERENCES ASSETS(id);
ALTER TABLE AUDIT_LOGS ADD COLUMN finding_id UUID REFERENCES GOVERNANCE_FINDINGS(id);

-- 4. GOVERNANCE_FINDINGS
ALTER TABLE GOVERNANCE_FINDINGS ADD COLUMN title VARCHAR(500) NOT NULL DEFAULT 'Untitled Finding';
ALTER TABLE GOVERNANCE_FINDINGS ADD COLUMN description TEXT NOT NULL DEFAULT '';
ALTER TABLE GOVERNANCE_FINDINGS ADD COLUMN severity VARCHAR(50) NOT NULL DEFAULT 'info';

-- 5. LINEAGE_EDGES
ALTER TABLE LINEAGE_EDGES ADD COLUMN pipeline_schedule VARCHAR(100);
```

### Required Nullable (`0..1`) Foreign Keys (5 Total)

| Table | Column | Why It Must Be Nullable |
|-------|--------|-------------------------|
| `OBSERVATIONS` | `incident_id` | Baseline observations exist before any incident is injected |
| `TRUST_ASSESSMENTS` | `incident_id` | Pre-incident trust assessments have no incident |
| `GOVERNANCE_FINDINGS` | `incident_id` | Seeded & ingestion findings (PII, ownership) are independent of incidents |
| `AUDIT_LOGS` | `review_id` | Entries like `finding_created`, `asset_ingested`, `incident_injected` have no review |
| `ROOT_CAUSE_CANDIDATES` | `pipeline_run_id` | Upstream staleness candidates may not map to a single failed run |

---

## Teammate Handoff & Integration Guides

### For Ajit (Core Frontend — ✅ Implemented in `frontend/`)
- **App Guide:** [`frontend/README.md`](./frontend/README.md)
- **Tracked Backend Gaps:** [`frontend/BACKEND_GAPS.md`](./frontend/BACKEND_GAPS.md) *(note: gap #7 regarding stale `API_HANDOFF_FOR_AJIT_AND_NEEL.md` is now resolved)*
- **Known Commit Issue (`79dd24a`):** Root `.gitignore` line 13 (`lib/`) excluded `frontend/src/lib/` (`cn.ts`, `derive.ts`), causing `npm run test` (Vitest) and `npm run build` (`tsc -b && vite build`) to fail until `frontend/src/lib/` is added.
- **API Contract & Schema:** [`backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md`](./backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md), [`backend/docs/openapi.json`](./backend/docs/openapi.json) (`src/api/schema.d.ts` generated via `npm run gen:api`)
- **Stack:** React 18, TypeScript (strict), Vite 6, Tailwind CSS, TanStack Query, Zustand, `@xyflow/react` + `@dagrejs/dagre`, Recharts, Sonner, MSW, Vitest, Playwright
- **Routes:** `/` (Command Center: Lineage + Trust/Diagnose/Observe inspector), `/catalog`, `/catalog/:assetId`, `/governance`, `/audit`

### For Neel (Database, Governance/Trust UI & DevOps)
- **Database Contract:** [`backend/docs/DB_CONTRACT_FOR_NEEL.md`](./backend/docs/DB_CONTRACT_FOR_NEEL.md)
- **Abstract Interface:** [`backend/app/repositories/base.py`](./backend/app/repositories/base.py) (`25` `async def` abstract methods)
- **API Contract (for Trust/Governance UI):** [`backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md`](./backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md)
- **Key `ACM_Schema_2` Highlights:** 13 tables mapped column-by-column, 5 required DDL additions (`ASSETS`, `INCIDENTS`, `AUDIT_LOGS`, `GOVERNANCE_FINDINGS`, `LINEAGE_EDGES`), 5 nullable (0..1) foreign keys, and vertical → horizontal pivot logic for `ASSET_BASELINES` / `OBSERVATIONS`. Set `STORAGE_BACKEND=sql` in `.env` once wired in `backend/app/dependencies.py`.

### For Subrav (ML & Decision Intelligence) — ✅ Integrated
- **Package:** [`ML/`](./ML/README.md) (`ML/subrav_engine.py`, `ML/requirements.txt`, `ML/tests/test_ml_engine.py`)
- **Backend Adapters:** `backend/app/ml/engine.py` and `backend/app/ml/interface.py` re-export `ML.subrav_engine` (deterministic fallback retained in `backend/app/ml/fallback_engine.py` for reference).
- **Contract:** [`backend/docs/ML_CONTRACT_FOR_SUBRAV.md`](./backend/docs/ML_CONTRACT_FOR_SUBRAV.md)

---

## PS2 Deliverables Checklist (`WCE_Hackathon_2027_PS2 (1).pdf`)

### Must-Have
- [x] Small connected asset catalog (5 synthetic datasets with technical schemas, business terms, owners, governance rules)
- [x] Upstream-to-downstream lineage chain (`raw_orders_db` → `stg_order_events` → `fact_daily_revenue` → `exec_finance_dashboard` & `ml_churn_features`)
- [x] Operational quality monitoring (4 signals: freshness, volume, schema, null rate) & reproducible injected failures (`upstream_staleness`, `volume_drop`, `schema_drift`)
- [x] Evidence-based root-cause ranking with explicit evidence and uncertainty caveats
- [x] Downstream impact propagation (`direct` vs `indirect_downstream`, dashboard/report escalation to `critical`)
- [x] Explainable, purpose-aware trust assessment (4 dimensions × 3 intended uses)
- [x] Human governance review (`approved` / `rejected` / `needs_review` with required reviewer name & note, persisted audit log)
- [x] Brief technical note ([`docs/TECHNICAL_NOTE.md`](./docs/TECHNICAL_NOTE.md))
- [x] Integrated React frontend UI ([`frontend/`](./frontend/README.md) — `TrustDB` 5-stage UI, commit `79dd24a`)

### Good-to-Have (Implemented in Prototype)
- [x] Automated metadata ingestion API (`POST /api/v1/assets/ingest`) with auto-generated `pending` PII & ownership findings
- [x] Statistical anomaly detection (MAD z-score, `IsolationForest` multivariate outlier scoring, cross-asset Pearson correlation)
- [x] Multiple failure scenarios (`upstream_staleness`, `volume_drop`, `schema_drift`) + reset API
- [x] Rich filterable audit log (`asset_id`, `action`, `actor`, `finding_id`, `limit`)
- [x] Multi-hop BFS lineage subgraph traversal (`depth_upstream`, `depth_downstream`)

---

## Repository Structure

```text
ACM Hackathon/
├── .kiro/steering/
│   └── backend-rules.md             # FastAPI, UTC, Repository Pattern & PS2 guardrails
├── ML/                              # ML & Analytics package (Subrav — integrated)
│   ├── __init__.py                  # Package exports
│   ├── README.md                    # ML package guide
│   ├── requirements.txt             # numpy, pandas, scikit-learn
│   ├── subrav_engine.py             # Statistical anomaly, RCA, impact & trust engine
│   └── tests/
│       ├── conftest.py
│       └── test_ml_engine.py        # 6 unit tests
├── backend/                         # FastAPI backend (Om)
│   ├── app/
│   │   ├── main.py                  # FastAPI app + lifespan seeding
│   │   ├── config.py                # Pydantic Settings from .env
│   │   ├── dependencies.py          # Repository DI (memory | sql)
│   │   ├── data/
│   │   │   ├── seed_estate.py       # 5-asset synthetic enterprise estate
│   │   │   └── sample_ingest_asset.json
│   │   ├── ml/
│   │   │   ├── engine.py            # Thin adapter → ML.subrav_engine
│   │   │   ├── interface.py         # Public signatures → ML.subrav_engine
│   │   │   └── fallback_engine.py   # Rule-based reference fallback
│   │   ├── repositories/
│   │   │   ├── base.py              # BaseRepository (25 async abstract methods)
│   │   │   └── memory.py            # InMemoryRepository (deepcopy + BFS)
│   │   ├── routers/                 # 6 routers (18 endpoints total)
│   │   │   ├── catalog.py
│   │   │   ├── lineage.py
│   │   │   ├── observability.py
│   │   │   ├── incidents.py
│   │   │   ├── trust.py
│   │   │   └── governance.py
│   │   ├── schemas/                 # Pydantic v2 contracts (27 OpenAPI schemas)
│   │   │   ├── asset.py
│   │   │   ├── lineage.py
│   │   │   ├── observability.py
│   │   │   ├── incident.py
│   │   │   ├── trust.py
│   │   │   └── governance.py
│   │   └── services/
│   │       └── incident_simulator.py
│   ├── docs/
│   │   ├── API_HANDOFF_FOR_AJIT_AND_NEEL.md
│   │   ├── DB_CONTRACT_FOR_NEEL.md
│   │   ├── ML_CONTRACT_FOR_SUBRAV.md
│   │   └── openapi.json             # Exported OpenAPI 3.1 schema (18 paths, 27 schemas)
│   ├── scripts/
│   │   ├── demo_rehearsal.py        # 5-stage flagship demo walkthrough
│   │   ├── export_openapi.py        # OpenAPI JSON exporter
│   │   └── ingest_metadata.py       # Sample asset ingestion CLI
│   ├── tests/                       # 49 backend tests
│   │   ├── conftest.py
│   │   ├── test_audit_log_filtering.py   # 5 tests
│   │   ├── test_catalog_and_lineage.py   # 12 tests
│   │   ├── test_governance_and_e2e.py    # 14 tests
│   │   ├── test_incidents_and_trust.py   # 8 tests
│   │   └── test_metadata_ingestion.py    # 10 tests
│   └── requirements.txt             # FastAPI, uvicorn, pydantic, pytest, httpx
├── docs/
│   └── TECHNICAL_NOTE.md            # PS2 must-have technical note
├── frontend/                        # React 18 + TS + Vite 5-stage UI (Ajit — integrated)
│   ├── README.md                    # Frontend quick start & scripts
│   ├── BACKEND_GAPS.md              # Client-side tracked backend gaps
│   ├── package.json                 # React, TanStack Query, Zustand, xyflow, Recharts, Vitest, Playwright
│   ├── .env.example                 # VITE_API_BASE_URL, VITE_USE_MOCKS
│   ├── e2e/
│   │   └── flagship-demo.spec.ts    # End-to-end 5-stage Playwright demo test
│   └── src/
│       ├── App.tsx                  # Routes: /, /catalog, /catalog/:assetId, /governance, /audit
│       ├── api/                     # client.ts, keys.ts, queries.ts, schema.d.ts, types.ts
│       ├── components/              # AppShell, AssetTypeIcon, Feedback, Modal, StatusBadge
│       ├── features/
│       │   ├── catalog/             # CatalogPage (+test), AssetDetailPage, IngestDialog
│       │   ├── controls/            # ControlBar (Simulate, Reset, banners)
│       │   ├── diagnosis/           # ObservePanel (Recharts), DiagnosePanel (RCA + blast radius)
│       │   ├── lineage/             # LineageGraph (@xyflow/react + dagre)
│       │   ├── review/              # GovernancePage (+test), ReviewDialog, AuditLogPage
│       │   └── trust/               # TrustBadge, TrustPanel (4-dim + 3-way compare)
│       ├── mocks/                   # MSW browser/server handlers + seed fixtures
│       ├── pages/
│       │   └── CommandCenterPage.tsx
│       └── stores/
│           └── ui.ts                # Zustand persisted UI state
├── .env.example                     # Environment template
├── .gitignore                       # Python, venv, .env, SQLite, caches
├── AGENTS.md                        # AI/developer onboarding & boundaries
├── PROGRESS.md                      # Phased execution tracker
├── README.md                        # This file
├── WCE_Hackathon_2027_PS2 (1).pdf
└── WCE Hackathon 2027 Problem Statement & Solution Overview.pdf  # untracked locally
```

---

## Team Git Workflow & Branching Rules

- **Feature branches:** `feat/db-neel`, `feat/gov-ui-neel`, `feat/ml-subrav`, `feat/core-ui-ajit`
- **Pull before branching / PR:** `git pull --ff-only origin main`
- **Pre-merge checks:** run both `backend/tests` and `ML/tests`, update `PROGRESS.md`
- **Never commit:** `.venv/`, `backend/.venv/`, `.env`, `*.db`, `__pycache__/`, `.pytest_cache/`

---

## License

MIT License — WCE ACM Hackathon 2027
