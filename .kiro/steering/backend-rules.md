# Backend Rules — FastAPI Enterprise Data Trust Platform

## Technology Stack

- **Python 3.11+**
- **FastAPI** with Pydantic v2
- **Modular routers** under `/api/v1`
- **Pydantic v2**: Always use `ConfigDict(from_attributes=True)` for ORM compatibility

## Critical Conventions

### Timezone-Aware UTC Timestamps

Always use timezone-aware UTC timestamps:

```python
from datetime import datetime, timezone

# ✅ CORRECT
timestamp = datetime.now(timezone.utc)

# ❌ NEVER USE
timestamp = datetime.utcnow()  # Returns naive datetime
```

### Repository Pattern (MANDATORY)

**Routes and services MUST NEVER query a database directly.**

- All data access goes through `BaseRepository` abstract interface
- Controlled by `STORAGE_BACKEND` environment variable (`memory` | `sql`)
- Enables Neel to plug in SQL implementation without touching routes
- Routes depend on `BaseRepository`, never on concrete implementations

```python
# ✅ CORRECT
async def my_route(repo: BaseRepository = Depends(get_repository)):
    assets = await repo.list_assets()

# ❌ WRONG
def my_route(db: Session = Depends(get_db)):
    assets = db.query(Asset).all()
```

## Domain-Specific Rules

### Evidence & Uncertainty Rule

Every Root-Cause Analysis (RCA) response MUST include:

1. **Explicit evidence items** for each candidate cause
2. **Plausibility rank/confidence** score
3. **`uncertainty_note`** stating it is a plausible evidence-supported explanation, **not definitive proof**

Example:

```json
{
  "root_cause_candidates": [
    {
      "asset_id": "warehouse.orders",
      "plausibility_rank": 1,
      "confidence_score": 0.78,
      "evidence": [
        "Last refresh timestamp: 6 hours ago (expected: hourly)",
        "Upstream ETL job 'daily_orders_sync' failed at 03:14 UTC"
      ],
      "uncertainty_note": "This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality."
    }
  ]
}
```

### Human-in-the-Loop Governance Rule

Suggested findings (quality alerts, ownership gaps, semantic/PII classifications) MUST:

1. **Always start as `pending` status** — NEVER auto-approved
2. **Require explicit human review decision**: `approved`, `rejected`, or `needs_review`
3. **Capture `reviewer_name`** (non-empty string)
4. **Require non-empty `note`** explaining the decision

```python
class GovernanceReviewRequest(BaseModel):
    decision: FindingStatus  # approved, rejected, needs_review
    reviewer_name: str = Field(..., min_length=1)
    note: str = Field(..., min_length=1)  # Must explain reasoning
```

### Purpose-Aware Trust Rule

Trust assessments MUST:

1. **Expose contributing dimensions**: `freshness`, `quality`, `lineage_provenance`, `governance_status`
2. **Be parameterized by `intended_use`**:
   - `executive_financial_reporting` (high compliance, low tolerance)
   - `ml_model_training` (quality & freshness critical)
   - `internal_exploratory_analysis` (more tolerance)
3. **Explain how active incidents affect the score**

Example:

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
  "explanation": "Trust degraded due to active upstream staleness incident (warehouse.orders, 6h stale). Freshness dimension weighted heavily for executive financial reporting."
}
```

## Progress Discipline

**After completing any implementation task**, always update `PROGRESS.md`:

1. Mark completed checkboxes with `[x]`
2. Add a concise timestamped entry under the session log
3. Note any blockers or handoff requirements

## Team Boundaries (CRITICAL)

### Om (You)

- FastAPI backend routes, API contracts
- Incident simulation orchestration
- Integration layer
- **Must use Repository Pattern for all data access**
- **Must use ML interface for all analytics**

### Neel

- Actual database setup (SQLAlchemy/PostgreSQL or SQLite)
- Governance/Trust UI
- Docker/deployment
- **Implements concrete `BaseRepository` with `STORAGE_BACKEND=sql`**

### Subrav

- Pure-Python ML/Analytics logic (`ML/subrav_engine.py`, `ML/tests/`)
- Anomaly detection, RCA ranking, impact propagation
- Purpose-aware trust assessment
- **Re-exported via `backend/app/ml/engine.py` and `backend/app/ml/interface.py`**

### Ajit

- Core Frontend (Catalog UI, Lineage Graph, RCA Evidence Panel, Incident Trigger Bar)
- **Consumes API contracts defined by Om**
