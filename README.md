# Intelligent Enterprise Data Trust & Autonomous Operations Platform

**WCE ACM Hackathon 2027 — Problem Statement 2**  
**Repository:** [https://github.com/Ommali8421/ACM-Hackathon.git](https://github.com/Ommali8421/ACM-Hackathon.git)

---

## Project Overview

An enterprise-grade **Data Trust & Observability Platform** demonstrating the complete 5-stage integrated workflow:

**Discover → Connect → Observe → Diagnose → Review**

The platform unifies metadata cataloging, lineage tracking, anomaly detection, evidence-based root cause analysis, downstream impact propagation, and human-in-the-loop governance into a cohesive system designed for real-world enterprise data estates.

---

### Current Backend Status

✅ **Live & Ready on `main` Branch**

- **18 FastAPI endpoints** across 6 routers (Catalog, Lineage, Observability, Incidents, Trust, Governance)
- **27 Pydantic v2 schemas** (strict API contracts for frontend & database integration)
- **49/49 passing `pytest` tests** (100% test coverage across catalog, lineage, incidents, trust, governance)
- **Seeded 5-asset synthetic enterprise estate:**
  - **Lineage DAG:** `raw_orders_db` → `stg_order_events` → `fact_daily_revenue` → `exec_finance_dashboard` & `ml_churn_features`
  - Realistic metadata: owners, business terms, schema columns, quality baselines, pipeline execution logs
- **Working in-memory repository** (`InMemoryRepository` with BFS lineage traversal, deepcopy immutability)
- **Deterministic fallback analytics engine** (rule-based anomaly detection, evidence-based RCA, impact propagation, purpose-aware trust)
- **Frontend, Database, and ML teammates completely unblocked:**
  - Interactive Swagger UI at `http://localhost:8000/docs`
  - Detailed handoff contracts in `backend/docs/`
  - OpenAPI schema exported to `backend/docs/openapi.json`

---

## Team Ownership Matrix

| Component | Owner | Responsibility | Status |
|-----------|-------|----------------|--------|
| **Backend & Data Architecture** | **Om Mali** | FastAPI APIs, Pydantic contracts, incident simulation & reset engine, metadata ingestion, audit filtering, integration hub (`backend/`) | ✅ **Standalone Complete** |
| **Database & Schema** | **Neel** | `SQLRepository` + PostgreSQL (`ACM_Schema_2`), 13-table schema with 5 required column additions, `STORAGE_BACKEND=sql` integration | 📝 Spec Ready |
| **Governance & Trust Frontend** | **Neel** | Trust assessment UI, governance review panel, finding approval workflows | 📝 Spec Ready |
| **DevOps & Deployment** | **Neel** | Docker Compose, PostgreSQL/SQLite setup, environment config, technical documentation | 📝 Spec Ready |
| **ML & Decision Intelligence** | **Subrav Bhande** | Anomaly detection, evidence-based RCA ranker, downstream impact propagation, purpose-aware trust engine (`backend/app/ml/`) | 📝 Spec Ready |
| **Core Frontend** | **Ajit Mangsulekar** | Asset Catalog UI, interactive Lineage & Impact Graph, Anomaly/RCA Evidence Panel, Live Incident Trigger Bar (React, D3.js/Cytoscape) | 📝 Spec Ready |

**Legend:**
- ✅ **Standalone Complete:** Implemented, tested, documented (100%)
- 📝 **Spec Ready:** Contracts documented, awaiting implementation

---

## Quick Start — Run the Backend Locally

### Prerequisites

- Python 3.11+ ([Download](https://www.python.org/downloads/))
- Git ([Download](https://git-scm.com/))

### Installation (Windows PowerShell)

```powershell
# 1. Clone repository
git clone https://github.com/Ommali8421/ACM-Hackathon.git
cd ACM-Hackathon

# 2. Navigate to backend
cd backend

# 3. Create virtual environment
python -m venv .venv

# 4. Activate virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# 5. Install dependencies
pip install -r requirements.txt

# 6. Copy environment template
cp ..\.env.example ..\.env

# 7. Run FastAPI server
uvicorn app.main:app --reload --port 8000
```

### Installation (macOS/Linux Bash)

```bash
# 1. Clone repository
git clone https://github.com/Ommali8421/ACM-Hackathon.git
cd ACM-Hackathon

# 2. Navigate to backend
cd backend

# 3. Create virtual environment
python3 -m venv .venv

# 4. Activate virtual environment (macOS/Linux)
source .venv/bin/activate

# 5. Install dependencies
pip install -r requirements.txt

# 6. Copy environment template
cp ../.env.example ../.env

# 7. Run FastAPI server
uvicorn app.main:app --reload --port 8000
```

---

### Direct Links

- **Interactive Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health Check:** [http://localhost:8000/health](http://localhost:8000/health)

---

### Verification Commands

```powershell
# 1. Run full test suite (49 tests)
pytest tests -q

# Output: 49 passed in 1.23s

# 2. Run 5-stage flagship demo rehearsal
python -u scripts/demo_rehearsal.py

# Output: 5-stage walkthrough with trust score degradation (0.953 → 0.294) and recovery

# 3. Run automated metadata ingestion script
python -u scripts/ingest_metadata.py

# Output: Ingests analytics.marketing_attribution_mart with auto-generated PII finding
```

---

## Teammate Handoff & Integration Guides

### For Ajit (Core Frontend Developer)

#### Integration Resources

- **Primary API Contract:** `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md`
- **OpenAPI Schema:** `backend/docs/openapi.json`
- **Interactive Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs) (live after starting backend)

#### Key Endpoints Summary

| **Stage** | **Endpoint** | **Purpose** |
|-----------|-------------|-------------|
| **Health** | `GET /health` | Health check |
| **Discover (Catalog)** | `GET /api/v1/assets` | List all assets (supports search `?q=`, filter `?asset_type=`, `?owner=`, `?tag=`) |
| | `GET /api/v1/assets/{asset_id}` | Get asset detail (schema, business terms, governance rules) |
| | `GET /api/v1/assets/{asset_id}/signals` | Get latest observability signals (baseline + recent observations) |
| | `POST /api/v1/assets/ingest` | Ingest new asset metadata (auto-generates `pending` PII/ownership findings) |
| **Connect (Lineage)** | `GET /api/v1/lineage` | Full estate lineage graph (all nodes + edges) |
| | `GET /api/v1/lineage/{asset_id}` | Asset-centric subgraph (`?depth_upstream=2`, `?depth_downstream=2`) |
| **Observe (Observability)** | `GET /api/v1/observability/anomalies` | Detect anomalies across estate (`?asset_id=`, `?anomalous_only=true`) |
| **Diagnose (Incidents & RCA)** | `POST /api/v1/incidents/inject` | Simulate incident (`scenario`: `upstream_staleness`, `volume_drop`, `schema_drift`) |
| | `GET /api/v1/incidents` | List active incidents |
| | `GET /api/v1/incidents/{incident_id}/diagnosis` | Get RCA with evidence (root cause candidates + downstream impact) |
| | `POST /api/v1/incidents/reset` | Clear incidents, restore baselines (dev/demo reset) |
| **Trust Assessment** | `GET /api/v1/trust/{asset_id}` | Evaluate trust score (`?intended_use=executive_financial_reporting`, `ml_model_training`, `internal_exploratory_analysis`) |
| | `GET /api/v1/trust/{asset_id}/compare` | Compare trust across all 3 intended use cases |
| **Review (Governance & Audit)** | `GET /api/v1/governance/findings` | List governance findings (`?status=`, `?asset_id=`, `?finding_type=`) |
| | `GET /api/v1/governance/findings/{finding_id}` | Get finding detail |
| | `POST /api/v1/governance/findings/{finding_id}/review` | Submit human review (requires `decision`, `reviewer_name`, `note` — all non-empty) |
| | `GET /api/v1/governance/audit-log` | Audit trail (`?asset_id=`, `?action=`, `?actor=`, `?finding_id=`, `?limit=100`) |

#### Recommended Frontend Flow

1. **Catalog Browser:** Fetch `GET /api/v1/assets` with search/filter, display as cards/table
2. **Asset Detail View:** Fetch `GET /api/v1/assets/{asset_id}` + `/signals` for schema & quality timeline
3. **Lineage Graph:** Fetch `GET /api/v1/lineage` or `/lineage/{asset_id}` → Render with D3.js/Cytoscape
4. **Incident Trigger Bar:** User selects target asset → `POST /api/v1/incidents/inject` → Returns `incident_id`
5. **RCA Evidence Panel:** Fetch `GET /api/v1/incidents/{incident_id}/diagnosis` → Display ranked candidates with evidence bullets
6. **Trust Dashboard:** Fetch `GET /api/v1/trust/{asset_id}?intended_use=executive_financial_reporting` → Show dimension breakdown chart (freshness, quality, lineage, governance)
7. **Governance Review UI:** Fetch `GET /api/v1/governance/findings?status=pending` → Display review form → `POST /findings/{finding_id}/review`
8. **Reset Button:** `POST /api/v1/incidents/reset` → Returns to healthy baseline state

---

### For Neel (Database, Governance/Trust UI & DevOps)

#### Integration Resources

- **Primary Database Contract:** `backend/docs/DB_CONTRACT_FOR_NEEL.md`
- **Abstract Repository Interface:** `backend/app/repositories/base.py` (19 method signatures)
- **Governance/Trust UI API Contract:** `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md` (same endpoints as Ajit)

#### ACM_Schema_2 Sync Checklist

**COMPREHENSIVE: All 13 Tables Mapped**

Your existing PostgreSQL schema (`ACM_Schema_2`) with 13 tables and UUID primary keys is **fully mapped** in `DB_CONTRACT_FOR_NEEL.md`. Before writing DDL:

##### Required Schema Additions (5 Total)

1. **`ASSETS` Table:**
   - `asset_key VARCHAR(255) UNIQUE NOT NULL` (business identifier, maps to `AssetDetail.asset_id`)
   - `tags JSONB DEFAULT '[]'` (classification tags)
   - `governance_rules JSONB DEFAULT '[]'` (array of governance rules)
   - `sensitivity_level VARCHAR(50)` (`public`, `internal`, `confidential`, `restricted`)
   - Rename `business_term` → `business_terms`, convert to `JSONB`

2. **`INCIDENTS` Table:**
   - `target_asset_id UUID REFERENCES ASSETS(id) NOT NULL` (asset where incident originated)

3. **`AUDIT_LOGS` Table:**
   - `actor VARCHAR(255) NOT NULL` (who performed the action)
   - `asset_id UUID REFERENCES ASSETS(id)` (nullable 0..1)
   - `finding_id UUID REFERENCES GOVERNANCE_FINDINGS(id)` (nullable 0..1)

4. **`GOVERNANCE_FINDINGS` Table:**
   - `title VARCHAR(500) NOT NULL` (short finding title)
   - `description TEXT NOT NULL` (detailed description)
   - `severity VARCHAR(50) NOT NULL` (`info`, `warning`, `critical`)

5. **`LINEAGE_EDGES` Table:**
   - `pipeline_schedule VARCHAR(100)` (cron expression, e.g., `'0 2 * * *'`)
   - Derive `last_run_status`/`last_run_at` via `LATERAL` join to `PIPELINE_RUNS` (see `DB_CONTRACT_FOR_NEEL.md` Section 2)

##### Critical: 5 Nullable (0..1) Foreign Keys

These FKs MUST be nullable to match business logic:

| Table | Column | Reason |
|-------|--------|--------|
| `OBSERVATIONS` | `incident_id` | Observations exist before incidents are injected |
| `TRUST_ASSESSMENTS` | `incident_id` | Pre-incident baseline trust assessments have no incident |
| `GOVERNANCE_FINDINGS` | `incident_id` | Findings can be created independently of incidents |
| `AUDIT_LOGS` | `review_id` | Audit entries for `finding_created`, `asset_ingested`, `incident_injected` have no review |
| `ROOT_CAUSE_CANDIDATES` | `pipeline_run_id` | Some RCA candidates reference upstream staleness, not specific runs |

##### Vertical → Horizontal Pivot Logic

Your normalized vertical `ASSET_BASELINES` and `OBSERVATIONS` tables (one row per `metric_type` or `signal_type`) must be **pivoted to grouped horizontal Pydantic models**:

**Neel's Normalized Schema:**
```sql
ASSET_BASELINES: (asset_id, metric_type, baseline_value, tolerance_pct)
-- metric_type: 'freshness', 'row_count', 'column_count', 'null_rate', 'column_names'
```

**Om's Grouped Pydantic:**
```python
class QualitySignalBaseline(BaseModel):
    asset_id: str
    expected_refresh_interval_minutes: int | None
    expected_row_count_min: int | None
    expected_row_count_max: int | None
    expected_column_count: int | None
    expected_column_names: list[str]
    expected_null_rate_max: float | None
```

**SQLRepository Implementation:** See `DB_CONTRACT_FOR_NEEL.md` Section 5 & 6 for complete Python pivot logic.

##### Switching to SQL Backend

```env
# .env
STORAGE_BACKEND=sql  # Switch from 'memory' to 'sql'
```

**Om's routes depend on abstract `BaseRepository` ONLY** — your `SQLRepository` will plug in cleanly without touching any route code.

---

### For Subrav (ML & Decision Intelligence)

#### Integration Resources

- **Primary ML Contract:** `backend/docs/ML_CONTRACT_FOR_SUBRAV.md`
- **ML Interface:** `backend/app/ml/interface.py` (4 pure-Python function signatures with `NotImplementedError` stubs)
- **Reference Implementation (Fallback):** `backend/app/ml/fallback_engine.py` (rule-based logic for unblocking integration)

#### 4 Pure-Python Function Signatures

You implement these functions using **pure Python + standard libraries** (numpy, pandas, scikit-learn). Once implemented, we swap them into `backend/app/ml/engine.py` and verify immediately with `pytest`.

##### 1. `detect_anomalies(asset_id, baseline, recent_observations) -> list[AnomalyResult]`
- Compare recent observations vs baseline (freshness, row count, schema, null rate)
- Return anomalies with severity (`critical`, `warning`, `info`)

##### 2. `rank_root_causes(incident_id, incident_type, target_asset_id, lineage_graph, baselines, recent_observations) -> list[RootCauseCandidate]`
- Traverse lineage upstream from target asset
- Rank candidates by: anomaly severity + pipeline failures + proximity
- Return **>= 2 candidates** with 2-5 evidence items each (e.g., `"Pipeline 'daily_orders_sync' failed at 03:14 UTC"`)
- **CRITICAL:** Every candidate MUST include `uncertainty_note` (never presented as definitive proof)

##### 3. `propagate_downstream_impact(target_asset_id, incident_type, lineage_graph) -> list[ImpactedAsset]`
- Traverse downstream from target asset
- Classify impact: `direct` (1 hop), `indirect_downstream` (2+ hops)
- Assign severity based on hop distance and asset type (`report`/`dashboard` → escalate to `critical`)

##### 4. `evaluate_trust_for_purpose(asset_id, intended_use, baseline, recent_observations, active_incidents_count, governance_compliance_score) -> TrustAssessmentResponse`
- Calculate 4 dimension scores: `freshness`, `quality`, `lineage_provenance`, `governance_status`
- Weight dimensions by `intended_use`:
  - `executive_financial_reporting`: Freshness 35%, Quality 20%, Lineage 15%, Governance 30%
  - `ml_model_training`: Freshness 20%, Quality 40%, Lineage 25%, Governance 15%
  - `internal_exploratory_analysis`: Freshness 25%, Quality 30%, Lineage 25%, Governance 20%
- If `active_incidents_count > 0`: Apply incident multiplier (exec: 0.48, ML: 0.63, exploratory: 0.96) and calculate `trust_score_before_incidents`

**Complete sample I/O JSON examples in `ML_CONTRACT_FOR_SUBRAV.md`.**

---

## API Endpoints Overview

### Complete Endpoint Table (18 Endpoints)

| **Category** | **Method** | **Endpoint** | **Purpose** |
|--------------|-----------|-------------|-------------|
| **Health** | GET | `/health` | Health check |
| **Discover (Catalog)** | GET | `/api/v1/assets` | List all assets (search + filter) |
| | GET | `/api/v1/assets/{asset_id}` | Get asset detail |
| | GET | `/api/v1/assets/{asset_id}/signals` | Get quality signals |
| | POST | `/api/v1/assets/ingest` | Ingest metadata with auto-governance |
| **Connect (Lineage)** | GET | `/api/v1/lineage` | Full estate lineage graph |
| | GET | `/api/v1/lineage/{asset_id}` | Asset-centric lineage subgraph |
| **Observe (Observability)** | GET | `/api/v1/observability/anomalies` | Detect anomalies |
| **Diagnose (Incidents & RCA)** | POST | `/api/v1/incidents/inject` | Inject incident simulation |
| | GET | `/api/v1/incidents` | List active incidents |
| | GET | `/api/v1/incidents/{incident_id}/diagnosis` | Get RCA with evidence |
| | POST | `/api/v1/incidents/reset` | Reset to baseline |
| **Trust Assessment** | GET | `/api/v1/trust/{asset_id}` | Evaluate trust score |
| | GET | `/api/v1/trust/{asset_id}/compare` | Compare trust across purposes |
| **Review (Governance & Audit)** | GET | `/api/v1/governance/findings` | List findings |
| | GET | `/api/v1/governance/findings/{finding_id}` | Get finding detail |
| | POST | `/api/v1/governance/findings/{finding_id}/review` | Submit human review |
| | GET | `/api/v1/governance/audit-log` | Governance audit trail |

---

## Core Design Guardrails (Non-Negotiable PS2 Rules)

### 1. Evidence & Uncertainty First

**Rule:** Every Root-Cause Analysis (RCA) candidate MUST include:
- **Concrete evidence items** (2-5 explicit signals: pipeline failures, observed deviations, timestamp anomalies)
- **Plausibility rank** (1 = most plausible)
- **Confidence score** (capped at **<= 0.95**, never 1.0)
- **Explicit `uncertainty_note`:** *"This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality."*

**Why:** RCA is probabilistic inference, not deterministic diagnosis. We surface plausible explanations with supporting evidence, never claim definitive causality.

**Example RCA Candidate:**
```json
{
  "asset_id": "warehouse.orders",
  "plausibility_rank": 1,
  "confidence_score": 0.78,
  "evidence": [
    "Last refresh timestamp: 6 hours ago (expected: hourly)",
    "Upstream ETL job 'daily_orders_sync' failed at 03:14 UTC",
    "Direct upstream dependency of affected asset"
  ],
  "uncertainty_note": "This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality."
}
```

---

### 2. Human-in-the-Loop Governance

**Rule:** Suggested findings (quality alerts, ownership gaps, PII classifications, semantic tags) MUST:
- **Always start as `pending` status** — NEVER auto-approved
- **Require explicit human review decision:** `approved`, `rejected`, or `needs_review`
- **Capture `reviewer_name`** (non-empty string, min_length=1)
- **Require non-empty `note`** (min_length=1) explaining the decision
- **Persist full audit trail** (who reviewed, when, what decision, why)

**Why:** AI-suggested findings are assistive, not authoritative. All governance changes require explicit human judgment and accountability.

**Example Review Request:**
```json
{
  "decision": "approved",
  "reviewer_name": "alice.johnson",
  "note": "Confirmed: Upstream ETL job failure caused volume drop. Ops team notified."
}
```

**Validation:** FastAPI returns `422 Unprocessable Entity` if `decision=pending`, `reviewer_name=""`, or `note=""`.

---

### 3. Purpose-Aware Trust

**Rule:** Trust assessments MUST:
- **Expose 4 contributing dimensions:** `freshness`, `quality`, `lineage_provenance`, `governance_status`
- **Be parameterized by `intended_use`:**
  - `executive_financial_reporting` (high compliance, low tolerance for staleness)
  - `ml_model_training` (quality & freshness critical, moderate governance)
  - `internal_exploratory_analysis` (more tolerance across all dimensions)
- **Explain how active incidents affect the score** with visible incident multipliers (exec: 0.48, ML: 0.63, exploratory: 0.96)
- **Show trust_score_before_incidents** (hypothetical if incident resolved)

**Why:** Trust is not universal — the same asset has different trust levels depending on how it's used. Executive financial reports demand higher standards than exploratory sandbox queries.

**Example Trust Assessment:**
```json
{
  "trust_score": 0.42,
  "intended_use": "executive_financial_reporting",
  "dimensions": {
    "freshness": 0.30,
    "quality": 0.65,
    "lineage_provenance": 0.85,
    "governance_status": 0.90
  },
  "active_incidents_count": 1,
  "explanation": "Trust degraded due to active upstream staleness incident (warehouse.orders, 6h stale). Freshness dimension weighted heavily (35%) for executive financial reporting.",
  "trust_score_before_incidents": 0.863
}
```

**Purpose-Aware Weighting:**

| Intended Use | Freshness | Quality | Lineage | Governance |
|--------------|-----------|---------|---------|------------|
| `executive_financial_reporting` | 35% | 20% | 15% | 30% |
| `ml_model_training` | 20% | 40% | 25% | 15% |
| `internal_exploratory_analysis` | 25% | 30% | 25% | 20% |

---

## Repository Structure

```
ACM Hackathon/
├── .kiro/steering/              # Kiro AI coding rules
│   ├── backend-rules.md         # FastAPI conventions, timezone-aware UTC, Repository Pattern
│   └── AGENTS.md                # Team boundaries, anti-patterns
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point (lifespan seeding)
│   │   ├── config.py            # Pydantic Settings from .env
│   │   ├── dependencies.py      # Dependency injection (get_repository)
│   │   ├── schemas/             # Pydantic v2 models (27 schemas)
│   │   │   ├── asset.py
│   │   │   ├── lineage.py
│   │   │   ├── observability.py
│   │   │   ├── incident.py
│   │   │   ├── trust.py
│   │   │   └── governance.py
│   │   ├── repositories/        # Abstract data access layer
│   │   │   ├── base.py          # BaseRepository (19 method signatures)
│   │   │   └── memory.py        # InMemoryRepository (working implementation)
│   │   ├── ml/                  # ML interface layer
│   │   │   ├── interface.py     # Pure-Python function signatures (Subrav implements)
│   │   │   ├── fallback_engine.py # Deterministic fallback analytics
│   │   │   └── engine.py        # Analytics orchestration layer
│   │   ├── routers/             # FastAPI route modules (18 endpoints)
│   │   │   ├── catalog.py
│   │   │   ├── lineage.py
│   │   │   ├── observability.py
│   │   │   ├── incidents.py
│   │   │   ├── trust.py
│   │   │   └── governance.py
│   │   ├── services/            # Business logic
│   │   │   └── incident_simulation.py
│   │   └── data/                # Seed data
│   │       └── seed_estate.py   # 5-asset synthetic enterprise estate
│   ├── docs/                    # Team handoff contracts
│   │   ├── API_HANDOFF_FOR_AJIT_AND_NEEL.md
│   │   ├── DB_CONTRACT_FOR_NEEL.md
│   │   ├── ML_CONTRACT_FOR_SUBRAV.md
│   │   └── openapi.json         # OpenAPI 3.1 schema (18 endpoints, 27 schemas)
│   ├── scripts/                 # Utility scripts
│   │   ├── demo_rehearsal.py    # 5-stage flagship demo walkthrough
│   │   ├── ingest_metadata.py   # Automated metadata ingestion CLI
│   │   └── export_openapi.py    # OpenAPI schema generator
│   ├── tests/                   # Pytest test suite (49 tests)
│   │   ├── test_catalog_and_lineage.py         # 12 tests
│   │   ├── test_incidents_and_trust.py         # 8 tests
│   │   ├── test_governance_and_e2e.py          # 14 tests
│   │   ├── test_audit_log_filtering.py         # 7 tests
│   │   └── test_metadata_ingest.py             # 8 tests
│   ├── requirements.txt         # Python dependencies
│   └── pytest.ini               # Pytest configuration
├── frontend/                    # React UI (Ajit owns)
├── .env.example                 # Environment template
├── .gitignore                   # Python, virtualenv, pytest, .env, SQLite, OS, IDE
├── AGENTS.md                    # AI/developer onboarding guide
├── PROGRESS.md                  # Phased execution tracker (checkboxes + changelog)
└── README.md                    # This file
```

---

## Team Git Workflow & Branching Rules

### Branching Strategy

**NEVER commit directly to `main` once integration starts.**

#### Feature Branches

- **Neel (Database):** `feat/db-neel`
- **Neel (Governance/Trust UI):** `feat/gov-ui-neel`
- **Subrav (ML):** `feat/ml-subrav`
- **Ajit (Frontend):** `feat/core-ui-ajit`

#### Pull Request Workflow

```bash
# 1. Create feature branch
git checkout -b feat/db-neel

# 2. Make changes, commit frequently
git add backend/app/repositories/sql.py
git commit -m "feat(db): implement SQLRepository with pivot logic"

# 3. Pull latest main before PR
git checkout main
git pull origin main
git checkout feat/db-neel
git rebase main

# 4. Run tests (backend changes only)
cd backend
pytest tests -q

# 5. Push feature branch
git push -u origin feat/db-neel

# 6. Open Pull Request on GitHub
# Request review from Om before merging
```

#### Pre-Merge Checklist

- [ ] Pull latest `main` and resolve conflicts
- [ ] Run `pytest tests -q` (all tests pass)
- [ ] Update `PROGRESS.md` with completed tasks
- [ ] Request review from Om (backend integration) or Ajit (UI integration)

#### Never Commit

- `.venv/`, `backend/.venv/` (virtual environments)
- `.env` (secrets)
- Local `*.db` files (SQLite databases)
- `__pycache__/`, `.pytest_cache/` (Python cache)

---

## License

MIT License — WCE ACM Hackathon 2027

---

## Questions?

- **Backend/Database/ML Integration:** Contact **Om Mali**
- **Frontend API Integration:** Check `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md` or ping **Om**
- **DevOps/Docker:** Contact **Neel**
- **ML Analytics:** Check `backend/docs/ML_CONTRACT_FOR_SUBRAV.md` or ping **Om**

**Happy Building! 🚀**
