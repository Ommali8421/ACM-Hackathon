# API Handoff Documentation

**For:** Ajit (Frontend) and Neel (Database Implementation)  
**Base URL:** `http://localhost:8000/api/v1`  
**Interactive Docs:** `http://localhost:8000/docs` (Swagger UI)

---

## Quick Reference: All Endpoints

### 1. Catalog & Discovery

| Method | Endpoint | Purpose | Key Query Params |
|--------|----------|---------|------------------|
| GET | `/catalog/assets` | List all assets | `q` (search), `asset_type`, `owner`, `tags` |
| GET | `/catalog/assets/{asset_id}` | Get asset detail | - |
| GET | `/catalog/assets/{asset_id}/signals` | Get latest observability signals | - |

### 2. Lineage

| Method | Endpoint | Purpose | Key Query Params |
|--------|----------|---------|------------------|
| GET | `/lineage/graph` | Full lineage graph (nodes + edges) | - |
| GET | `/lineage/graph/{asset_id}` | Asset-centric subgraph | `max_hops` (default 2) |

### 3. Observability

| Method | Endpoint | Purpose | Key Query Params |
|--------|----------|---------|------------------|
| GET | `/observability/anomalies` | Detect anomalies across estate | `asset_id` (optional filter) |

### 4. Incidents & Diagnosis

| Method | Endpoint | Purpose | Key Body Fields |
|--------|----------|---------|-----------------|
| POST | `/incidents/inject` | Simulate incident | `scenario`: `upstream_staleness`, `volume_drop`, `schema_drift`<br>`target_asset_id` |
| GET | `/incidents/active` | List active incidents | - |
| GET | `/incidents/{incident_id}/diagnosis` | Get RCA with evidence | - |
| POST | `/incidents/reset` | Clear incidents, restore baselines | - |

### 5. Trust Assessment

| Method | Endpoint | Purpose | Key Query Params |
|--------|----------|---------|------------------|
| GET | `/trust/{asset_id}` | Evaluate trust score | `intended_use`: `executive_financial_reporting`, `ml_model_training`, `internal_exploratory_analysis` |

### 6. Governance

| Method | Endpoint | Purpose | Key Query Params |
|--------|----------|---------|------------------|
| GET | `/governance/findings` | List governance findings | `status`, `asset_id`, `finding_type` |
| GET | `/governance/findings/{finding_id}` | Get finding detail | - |
| POST | `/governance/findings/{finding_id}/review` | Submit human review | Body: `decision`, `reviewer_name`, `note` |
| GET | `/governance/audit-log` | Audit trail | `asset_id` (optional filter) |

---

## Sample JSON Payloads

### POST `/incidents/inject` - Upstream Staleness

```json
{
  "scenario": "upstream_staleness",
  "target_asset_id": "warehouse.orders"
}
```

**Response:**

```json
{
  "incident_id": "incident_0a1b2c3d",
  "scenario": "upstream_staleness",
  "target_asset_id": "warehouse.orders",
  "injected_at": "2025-01-27T14:32:10.123456+00:00",
  "status": "active"
}
```

### GET `/incidents/{incident_id}/diagnosis`

**Response:**

```json
{
  "incident_id": "incident_0a1b2c3d",
  "target_asset_id": "warehouse.orders",
  "root_cause_candidates": [
    {
      "asset_id": "source.raw_orders_db",
      "plausibility_rank": 1,
      "confidence_score": 0.75,
      "evidence": [
        "Pipeline 'ingest_raw_orders' failed at 2025-01-27 06:14 UTC",
        "Freshness anomaly: Last refresh timestamp 6 hours ago (expected: hourly)"
      ],
      "uncertainty_note": "This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality."
    },
    {
      "asset_id": "warehouse.orders",
      "plausibility_rank": 2,
      "confidence_score": 0.50,
      "evidence": [
        "Freshness anomaly: Last refresh timestamp 6 hours ago (expected: hourly)"
      ],
      "uncertainty_note": "This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality."
    }
  ],
  "downstream_impact": [
    {
      "asset_id": "staging.stg_order_events",
      "impact_severity": "high",
      "affected_dimensions": ["freshness", "quality"]
    },
    {
      "asset_id": "mart.fact_daily_revenue",
      "impact_severity": "critical",
      "affected_dimensions": ["freshness", "quality"]
    },
    {
      "asset_id": "dashboard.exec_finance_dashboard",
      "impact_severity": "critical",
      "affected_dimensions": ["freshness", "quality"]
    }
  ]
}
```

### GET `/trust/{asset_id}?intended_use=executive_financial_reporting`

**Response:**

```json
{
  "asset_id": "dashboard.exec_finance_dashboard",
  "trust_score": 0.42,
  "intended_use": "executive_financial_reporting",
  "dimensions": {
    "freshness": 0.30,
    "quality": 0.65,
    "lineage_provenance": 0.85,
    "governance_status": 0.90
  },
  "explanation": "Trust degraded due to active upstream staleness incident (warehouse.orders, 6h stale). Freshness dimension weighted heavily (35%) for executive financial reporting.",
  "assessed_at": "2025-01-27T14:35:10.123456+00:00"
}
```

### GET `/governance/findings?status=pending`

**Response:**

```json
{
  "findings": [
    {
      "finding_id": "finding_0001",
      "asset_id": "mart.fact_daily_revenue",
      "finding_type": "data_quality_alert",
      "severity": "high",
      "description": "Row count dropped 40% below baseline",
      "status": "pending",
      "detected_at": "2025-01-27T14:32:10.123456+00:00",
      "reviewed_by": null,
      "reviewed_at": null,
      "review_note": null
    }
  ],
  "total_count": 1
}
```

### POST `/governance/findings/{finding_id}/review`

**Request:**

```json
{
  "decision": "approve",
  "reviewer_name": "alice.johnson",
  "note": "Confirmed: Upstream ETL job failure caused volume drop. Ops team notified."
}
```

**Response:**

```json
{
  "finding_id": "finding_0001",
  "asset_id": "mart.fact_daily_revenue",
  "finding_type": "data_quality_alert",
  "severity": "high",
  "description": "Row count dropped 40% below baseline",
  "status": "approved",
  "detected_at": "2025-01-27T14:32:10.123456+00:00",
  "reviewed_by": "alice.johnson",
  "reviewed_at": "2025-01-27T14:40:22.654321+00:00",
  "review_note": "Confirmed: Upstream ETL job failure caused volume drop. Ops team notified."
}
```

---

## Governance → Trust Feedback Loop

**How pending findings affect trust scores:**

- **`pending`** findings: Subtract **0.20** from `governance_compliance_score`
- **`needs_review`** findings: Subtract **0.10** from `governance_compliance_score`
- **`approved`** or **`rejected`** findings: No penalty (0.0)

**Governance compliance score** is clamped to `[0.0, 1.0]` and contributes to the overall trust score based on purpose-aware weighting.

---

## Purpose-Aware Trust Weighting

| Intended Use | Freshness | Quality | Lineage | Governance |
|--------------|-----------|---------|---------|------------|
| `executive_financial_reporting` | 35% | 20% | 15% | 30% |
| `ml_model_training` | 20% | 40% | 25% | 15% |
| `internal_exploratory_analysis` | 25% | 30% | 25% | 20% |

**Incident Multipliers:**
- Executive financial reporting: **0.48** (strict penalty)
- ML model training: **0.63** (moderate penalty)
- Internal exploratory analysis: **0.96** (tolerant penalty)

---

## For Ajit (Frontend)

**Key UI Components:**

1. **Catalog Browser**: `GET /catalog/assets` with search/filter
2. **Asset Detail View**: `GET /catalog/assets/{asset_id}` + `/signals`
3. **Lineage Graph**: `GET /lineage/graph` or `/lineage/graph/{asset_id}`
4. **Incident Trigger Bar**: `POST /incidents/inject` with scenario dropdown
5. **Trust Dashboard**: `GET /trust/{asset_id}?intended_use=...` with dimension breakdown chart
6. **RCA Evidence Panel**: `GET /incidents/{incident_id}/diagnosis` showing candidates with evidence bullets
7. **Governance Review UI**: `GET /governance/findings` + `POST /findings/{finding_id}/review` form

**Recommended Flow:**

1. User selects target asset from catalog
2. Click "Inject Incident" → POST `/incidents/inject`
3. Backend returns `incident_id`
4. Frontend GETs `/incidents/{incident_id}/diagnosis` to show RCA panel
5. Frontend GETs `/trust/{asset_id}?intended_use=executive_financial_reporting` to show trust drop
6. User reviews governance findings → POST `/governance/findings/{finding_id}/review`
7. User clicks "Reset" → POST `/incidents/reset`

---

## For Neel (Database Implementation)

**Repository Pattern Enforcement:**

- All routes depend on `BaseRepository` (abstract interface in `app/repositories/base.py`)
- Current backend uses `InMemoryRepository` (controlled by `STORAGE_BACKEND=memory`)
- **Your task:** Implement `SQLRepository` with `STORAGE_BACKEND=sql`

**Key Repository Methods to Implement:**

```python
# Asset management
def list_assets(self, filters: dict[str, Any] | None = None) -> list[Asset]
def get_asset(self, asset_id: str) -> Asset | None
def get_latest_signals(self, asset_id: str) -> ObservabilitySignals | None
def get_baseline(self, asset_id: str) -> ObservabilityBaseline | None

# Lineage
def get_lineage_graph(self) -> LineageGraph
def get_asset_lineage_subgraph(self, asset_id: str, max_hops: int = 2) -> LineageGraph

# Incidents
def create_incident(self, incident: Incident) -> Incident
def list_active_incidents(self) -> list[Incident]
def get_incident(self, incident_id: str) -> Incident | None
def close_incident(self, incident_id: str)

# Governance
def list_findings(self, filters: dict[str, Any] | None = None) -> list[GovernanceFinding]
def get_finding(self, finding_id: str) -> GovernanceFinding | None
def update_finding_review(self, finding_id: str, review: GovernanceReviewRequest) -> GovernanceFinding
def get_audit_log(self, asset_id: str | None = None) -> list[AuditLogEntry]

# Reset (for demo/testing)
def reset_to_baseline()
```

**Tables to Create:**

- `assets` (id, name, type, owner, description, tags, metadata)
- `lineage_edges` (from_asset_id, to_asset_id, pipeline_name, last_run_status, last_run_at)
- `observability_signals` (asset_id, timestamp, row_count, freshness_lag_minutes, schema_drift, etc.)
- `observability_baselines` (asset_id, expected_row_count, expected_freshness_minutes, expected_column_count, expected_column_names)
- `incidents` (incident_id, scenario, target_asset_id, injected_at, status)
- `governance_findings` (finding_id, asset_id, finding_type, severity, description, status, reviewed_by, reviewed_at, review_note)
- `audit_log` (entry_id, asset_id, event_type, actor, timestamp, details)

**See `backend/docs/DB_CONTRACT_FOR_NEEL.md` for detailed table schemas and foreign key constraints.**

---

## Testing with Pytest

```powershell
cd backend
.venv\Scripts\python.exe -m pytest tests -v
```

**Test Coverage:**

- 12 catalog & lineage tests
- 8 incident & trust tests (all 3 scenarios)
- 14 governance & end-to-end tests

**All tests use function-scoped `client` fixture that calls `POST /incidents/reset` before each test to ensure clean state.**

---

## OpenAPI Schema

**Full OpenAPI 3.1 schema exported to:** `backend/docs/openapi.json`

You can import this into Postman, Insomnia, or any OpenAPI-compatible client to explore all endpoints, request/response schemas, and validation rules.

**Key Pydantic models** (in `backend/app/schemas/`):

- `Asset`, `AssetDetail`, `AssetType`
- `LineageGraph`, `LineageNode`, `LineageEdge`
- `ObservabilitySignals`, `ObservabilityBaseline`, `AnomalyResult`
- `Incident`, `IncidentDiagnosis`, `RootCauseCandidate`, `DownstreamImpact`
- `TrustAssessment`, `IntendedUse`
- `GovernanceFinding`, `GovernanceReviewRequest`, `FindingStatus`, `AuditLogEntry`

---

## Questions?

- **Ajit:** Check `http://localhost:8000/docs` for interactive API exploration
- **Neel:** See `backend/docs/DB_CONTRACT_FOR_NEEL.md` for SQLAlchemy model guidance
- **ML Analytics:** See `backend/docs/ML_CONTRACT_FOR_SUBRAV.md` for interface signatures

**Demo rehearsal script:** `backend/scripts/demo_rehearsal.py` walks through a 5-stage incident simulation workflow.
