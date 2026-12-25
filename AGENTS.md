# AGENTS.md — AI/Developer Onboarding Guide

## Repository Architecture

```text
ACM Hackathon/
├── .kiro/steering/
│   └── backend-rules.md         # FastAPI, UTC, Repository Pattern & PS2 guardrails
├── ML/                          # Pure-Python ML & Analytics package (Subrav)
│   ├── __init__.py              # Exports the 4 analytics functions
│   ├── README.md                # ML package setup & tests
│   ├── requirements.txt         # numpy, pandas, scikit-learn
│   ├── subrav_engine.py         # Anomaly, RCA, impact propagation, trust scoring
│   └── tests/
│       ├── conftest.py
│       └── test_ml_engine.py    # 6 unit tests
├── backend/                     # FastAPI backend (Om)
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point + lifespan seeding
│   │   ├── config.py            # Pydantic settings from .env
│   │   ├── dependencies.py      # Repository DI (memory | sql)
│   │   ├── data/                # seed_estate.py & sample_ingest_asset.json
│   │   ├── schemas/             # Pydantic v2 models (27 OpenAPI schemas)
│   │   ├── repositories/
│   │   │   ├── base.py          # Abstract BaseRepository (25 async methods)
│   │   │   └── memory.py        # InMemoryRepository
│   │   ├── ml/
│   │   │   ├── engine.py        # Thin adapter → ML.subrav_engine
│   │   │   ├── interface.py     # Public signatures → ML.subrav_engine
│   │   │   └── fallback_engine.py # Reference rule-based fallback
│   │   ├── routers/             # 6 FastAPI route modules (18 endpoints)
│   │   └── services/            # incident_simulator.py
│   ├── docs/
│   │   ├── API_HANDOFF_FOR_AJIT_AND_NEEL.md
│   │   ├── DB_CONTRACT_FOR_NEEL.md
│   │   ├── ML_CONTRACT_FOR_SUBRAV.md
│   │   └── openapi.json         # OpenAPI 3.1 schema
│   ├── scripts/                 # demo_rehearsal.py, ingest_metadata.py, export_openapi.py
│   ├── tests/                   # 49 backend tests
│   └── requirements.txt
├── docs/
│   └── TECHNICAL_NOTE.md        # PS2 must-have technical note
├── frontend/                    # React 18 + TS + Vite 5-stage UI (Ajit)
│   ├── README.md
│   ├── BACKEND_GAPS.md
│   ├── e2e/flagship-demo.spec.ts
│   └── src/                     # api, components, features, mocks, pages, stores
├── .env.example
├── PROGRESS.md
├── README.md
└── AGENTS.md                    # This file
```

## Team Ownership Matrix

| Component | Owner | Responsibility |
|-----------|-------|----------------|
| FastAPI routes, API contracts | **Om Mali** | Backend implementation, incident orchestration, integration |
| Database & Deployment | **Neel** | SQLAlchemy, PostgreSQL (`ACM_Schema_2`), `SQLRepository`, Docker, Governance/Trust UI |
| ML / Analytics | **Subrav Bhande** | Anomaly detection, RCA, impact propagation, trust scoring (`ML/`) |
| Core Frontend (`TrustDB` UI) | **Ajit Mangsulekar** | 5-stage React UI: Command Center, Catalog, Lineage Graph, Observe/Diagnose, Trust, Governance & Audit (`frontend/`) |

## Strict Boundary Rules

### Om (Backend Routes & Integration)
- ✅ Define API contracts (Pydantic schemas), routers, and services
- ✅ Orchestrate incident simulation and metadata ingestion
- ❌ **NEVER** query a database directly — use `BaseRepository`
- ❌ **NEVER** implement ML logic in routes — call `app.ml.engine` (which delegates to `ML.subrav_engine`)

### Neel (Database & Deployment)
- ✅ Implement concrete `SQLRepository` (`STORAGE_BACKEND=sql`)
- ✅ Set up SQLAlchemy models, Alembic migrations, Docker/docker-compose
- ❌ **DO NOT** modify route logic or API contracts without coordinating with Om

### Subrav (ML & Analytics)
- ✅ Maintain `ML/subrav_engine.py` and `ML/tests/`
- ✅ Use pure Python + `numpy`, `pandas`, `scikit-learn`
- ✅ Return Pydantic models defined in `backend/app/schemas/`
- ❌ **DO NOT** import FastAPI, SQLAlchemy, or database code inside `ML/`

### Ajit (Frontend)
- ✅ Build React UI consuming `/api/v1` endpoints
- ❌ **DO NOT** modify backend or ML code

## Local Setup (Windows PowerShell)

```powershell
# 1. Navigate to backend
cd backend

# 2. Create and activate virtual environment (Python 3.11+)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install BOTH backend and ML dependencies (required since ML/ integration)
pip install -r requirements.txt -r ..\ML\requirements.txt

# 4. Copy environment template
cp ..\.env.example ..\.env

# 5. Run FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Run & Test Commands

```powershell
# Health check & Swagger UI
curl http://localhost:8000/health
# Browser: http://localhost:8000/docs

# Backend test suite (49 tests) from backend/
.\.venv\Scripts\python.exe -m pytest tests -v

# ML unit tests (6 tests) from repo root
.\backend\.venv\Scripts\python.exe -m pytest ML/tests -v

# 5-stage demo rehearsal from backend/
.\.venv\Scripts\python.exe -u scripts/demo_rehearsal.py

# Frontend dev server & tests (from frontend/)
cd ..\frontend
cp .env.example .env
npm install
npm run dev                  # http://localhost:5173
npm run typecheck; npm run lint; npm run test; npm run build
npm run test:e2e             # Playwright E2E (requires backend on :8000)
```

## Critical Coding Conventions (see `.kiro/steering/backend-rules.md`)

1. **Timezone-aware UTC timestamps**: Always `datetime.now(timezone.utc)`, NEVER `datetime.utcnow()`
2. **Async Repository Pattern**: All `BaseRepository` methods are `async def`; always `await` them in routes/services
3. **Evidence & Uncertainty**: Every `RootCauseCandidate` must include explicit evidence items, capped confidence (`<= 0.95`), and `uncertainty_note`
4. **Human-in-the-Loop Governance**: Findings start `pending`, require explicit `approved` / `rejected` / `needs_review` with non-empty `reviewer_name` and `note`
5. **Purpose-Aware Trust**: Parameterized by `intended_use`, exposing all 4 dimensions (`freshness`, `quality`, `lineage_provenance`, `governance_status`)

## Anti-Patterns to Avoid

❌ **Direct database queries in routes**
```python
def get_assets(db: Session = Depends(get_db)):
    return db.query(Asset).all()
```

✅ **Use async `BaseRepository`**
```python
async def get_assets(repo: BaseRepository = Depends(get_repository)):
    return await repo.list_assets()
```

---

❌ **Implementing ML logic in routes**
```python
def diagnose_incident(incident_id: str):
    root_causes = calculate_plausibility(...)
```

✅ **Call `app.ml.engine` (backed by `ML.subrav_engine`)**
```python
from app.ml import engine

root_causes = engine.rank_root_causes(
    incident_id=incident.incident_id,
    incident_type=incident.incident_type,
    target_asset_id=incident.target_asset_id,
    lineage_graph=lineage,
    baselines=baselines,
    recent_observations=observations,
)
```

---

❌ **Auto-approving governance findings**
```python
finding.status = FindingStatus.approved  # No human review!
```

✅ **Start `pending`, require explicit human decision**
```python
finding.status = FindingStatus.pending
# Later, via POST /api/v1/governance/findings/{finding_id}/review:
finding.status = review.decision  # approved | rejected | needs_review
finding.reviewed_by = review.reviewer_name
finding.review_note = review.note
```

---

❌ **Naive datetime usage**
```python
timestamp = datetime.utcnow()
```

✅ **Timezone-aware UTC**
```python
from datetime import datetime, timezone
timestamp = datetime.now(timezone.utc)
```

## Team Handoff Contracts

- **For Neel**: `backend/docs/DB_CONTRACT_FOR_NEEL.md` (13-table `ACM_Schema_2` mapping + `BaseRepository` signatures)
- **For Subrav**: `backend/docs/ML_CONTRACT_FOR_SUBRAV.md` & `ML/README.md` (completed & integrated)
- **For Ajit & Neel (UI)**: `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md`, `backend/docs/openapi.json`, and http://localhost:8000/docs
