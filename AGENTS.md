# AGENTS.md — AI/Developer Onboarding Guide

## Repository Architecture

```
ACM Hackathon/
├── .kiro/steering/          # Kiro AI coding rules
├── backend/                 # FastAPI backend (Om)
│   ├── app/
│   │   ├── main.py         # FastAPI app entry point
│   │   ├── config.py       # Pydantic settings from .env
│   │   ├── schemas/        # Pydantic v2 models (API contracts)
│   │   ├── repositories/   # Abstract data access layer
│   │   │   └── base.py     # BaseRepository (Neel implements concrete)
│   │   ├── ml/             # ML interface layer
│   │   │   └── interface.py # Pure-Python signatures (Subrav implements)
│   │   ├── routers/        # FastAPI route modules (Om implements)
│   │   └── services/       # Business logic (Om implements)
│   ├── docs/               # Team handoff contracts
│   │   ├── DB_CONTRACT_FOR_NEEL.md
│   │   └── ML_CONTRACT_FOR_SUBRAV.md
│   └── requirements.txt
├── frontend/               # React UI (Ajit owns)
├── .env                    # Local environment config (gitignored)
├── .env.example            # Environment template
├── README.md               # Project overview
├── PROGRESS.md             # Phased execution tracker
└── AGENTS.md               # This file
```

## Team Ownership Matrix

| Component | Owner | Responsibility |
|-----------|-------|----------------|
| FastAPI routes, API contracts | **Om** | Backend implementation, incident orchestration |
| Database (SQL/ORM) | **Neel** | SQLAlchemy, PostgreSQL/SQLite, Repository implementation |
| ML/Analytics | **Subrav** | Anomaly detection, RCA, impact propagation, trust scoring |
| Frontend UI | **Ajit** | Catalog, Lineage Graph, RCA Evidence Panel, Incident Bar |

## Strict Boundary Rules

### Om (Backend Routes & Integration)

- ✅ Define API contracts (Pydantic schemas)
- ✅ Implement FastAPI routers and services
- ✅ Orchestrate incident simulation
- ❌ **NEVER** query database directly — use `BaseRepository`
- ❌ **NEVER** implement ML logic — call `backend/app/ml/interface.py`

### Neel (Database & Deployment)

- ✅ Implement concrete repository (`STORAGE_BACKEND=sql`)
- ✅ Set up SQLAlchemy models, migrations
- ✅ Configure Docker/docker-compose
- ❌ **DO NOT** modify route logic or API contracts

### Subrav (ML & Analytics)

- ✅ Implement `backend/app/ml/interface.py` functions
- ✅ Use pure Python + standard libraries (numpy, pandas, scikit-learn)
- ✅ Return Pydantic models defined in `backend/app/schemas/`
- ❌ **DO NOT** touch FastAPI routes or database code

### Ajit (Frontend)

- ✅ Build React UI consuming `/api/v1` endpoints
- ✅ Visualize lineage graph, RCA evidence, trust scores
- ❌ **DO NOT** modify backend code

## Local Backend Setup

```powershell
# 1. Navigate to backend
cd backend

# 2. Create virtual environment (Python 3.11+)
python -m venv venv

# 3. Activate virtual environment
.\venv\Scripts\Activate.ps1

# 4. Install dependencies
pip install -r requirements.txt

# 5. Copy environment template
cp ..\.env.example ..\.env

# 6. Run FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Run & Test Commands

```powershell
# Health check
curl http://localhost:8000/health

# Interactive API docs
# Open browser: http://localhost:8000/docs

# Run tests
pytest

# Type checking (optional)
mypy app/
```

## Coding Conventions

### Python Style

- **Python 3.11+** type hints everywhere
- **Pydantic v2** with `ConfigDict(from_attributes=True)`
- **FastAPI** dependency injection for repositories
- **Modular routers** under `/api/v1`

### Critical Rules (see `.kiro/steering/backend-rules.md`)

1. **Timezone-aware UTC timestamps**: Always `datetime.now(timezone.utc)`, NEVER `datetime.utcnow()`
2. **Repository Pattern**: Routes depend on `BaseRepository`, never concrete DB
3. **Evidence & Uncertainty**: RCA responses must include evidence items and uncertainty notes
4. **Human-in-the-Loop Governance**: Findings start `pending`, require explicit review with non-empty note
5. **Purpose-Aware Trust**: Trust scores parameterized by `intended_use`, expose dimension breakdown

## Anti-Patterns to Avoid

❌ **Direct database queries in routes**

```python
# WRONG
def get_assets(db: Session = Depends(get_db)):
    return db.query(Asset).all()
```

✅ **Use BaseRepository**

```python
# CORRECT
def get_assets(repo: BaseRepository = Depends(get_repository)):
    return repo.list_assets()
```

---

❌ **Implementing ML logic in routes**

```python
# WRONG
def diagnose_incident(incident_id: str):
    # ... ML logic here ...
    root_causes = calculate_plausibility(...)
```

✅ **Call ML interface**

```python
# CORRECT
from app.ml.interface import rank_root_causes

def diagnose_incident(incident_id: str, repo: BaseRepository):
    candidates = rank_root_causes(incident_id, repo.get_lineage(), repo.get_baselines())
```

---

❌ **Auto-approving governance findings**

```python
# WRONG
finding.status = FindingStatus.approved  # No human review!
```

✅ **Require explicit review**

```python
# CORRECT
finding.status = FindingStatus.pending  # Human must review
# ... later, after human decision ...
finding.status = review.decision
finding.reviewed_by = review.reviewer_name
finding.review_note = review.note
```

---

❌ **Naive datetime usage**

```python
# WRONG
timestamp = datetime.utcnow()
```

✅ **Timezone-aware UTC**

```python
# CORRECT
from datetime import datetime, timezone
timestamp = datetime.now(timezone.utc)
```

## Team Handoff Contracts

- **For Neel**: Read `backend/docs/DB_CONTRACT_FOR_NEEL.md` for exact table schemas and `BaseRepository` method signatures
- **For Subrav**: Read `backend/docs/ML_CONTRACT_FOR_SUBRAV.md` for function signatures and sample JSON I/O
- **For Ajit**: API documentation at `http://localhost:8000/docs` after starting backend server

## Progress Tracking

- **PROGRESS.md**: Check current phase, completed deliverables, and blockers
- **After completing any task**: Update checkboxes and add timestamped log entry
- **Before merging**: Ensure your phase's deliverables are 100% complete
