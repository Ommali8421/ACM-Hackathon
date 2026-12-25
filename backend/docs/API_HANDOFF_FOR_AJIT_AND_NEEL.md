# API Handoff Documentation

**For:** Ajit (Core Frontend) and Neel (Database & Governance/Trust UI)  
**Base URL:** `http://localhost:8000` (API routes mounted under `/api/v1`)  
**Interactive Docs:** `http://localhost:8000/docs` (Swagger UI) | `http://localhost:8000/redoc`  
**OpenAPI 3.1 Schema:** `backend/docs/openapi.json` (`18` endpoints, `27` schemas)

> **Setup note:** Install both `backend/requirements.txt` and `ML/requirements.txt` into `backend/.venv` before starting the server (`backend/app/ml/engine.py` imports `ML/subrav_engine.py`).
>
> **Frontend status:** Ajit's 5-stage React UI (`frontend/`, commit `79dd24a`) now consumes all endpoints below using types generated from `backend/docs/openapi.json` (`npm run gen:api`). See [`frontend/BACKEND_GAPS.md`](../../frontend/BACKEND_GAPS.md) for tracked API ergonomics items (e.g., `incident_id` FK on findings, explicit `response_model` on `/signals`, `/incidents/inject`, `/incidents/reset`, bulk trust endpoint). Gap #7 (stale handoff doc) is resolved here.

---

## Complete Endpoint Reference (18 Endpoints)

### Health

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/health` | Returns `status`, `timestamp`, `environment`, `storage_backend` |

### 1. Discover — Catalog & Metadata Ingestion

| Method | Endpoint | Purpose | Query Params / Body |
|--------|----------|---------|---------------------|
| `GET` | `/api/v1/assets` | List all assets (`list[AssetSummary]`) | `q` (search across name, description, tags, business terms), `asset_type`, `owner`, `tag` |
| `GET` | `/api/v1/assets/{asset_id}` | Get full asset detail (`AssetDetail`) | — |
| `GET` | `/api/v1/assets/{asset_id}/signals` | Get `baseline` + last 10 `recent_observations` | — |
| `POST` | `/api/v1/assets/ingest` | Upsert asset, add upstream lineage edges, save baseline, auto-generate `pending` PII / ownership findings (`MetadataIngestResponse`) | Body: `MetadataIngestRequest` (`asset`, `upstream_edges`, `baseline`) |

### 2. Connect — Lineage

| Method | Endpoint | Purpose | Query Params |
|--------|----------|---------|--------------|
| `GET` | `/api/v1/lineage` | Full estate lineage graph (`root_asset_id: ""`) | — |
| `GET` | `/api/v1/lineage/{asset_id}` | Asset-centric BFS subgraph (`LineageGraphResponse`) | `depth_upstream` (default `2`, `0–10`), `depth_downstream` (default `2`, `0–10`) |

### 3. Observe — Observability

| Method | Endpoint | Purpose | Query Params |
|--------|----------|---------|--------------|
| `GET` | `/api/v1/observability/anomalies` | Detect freshness, volume, schema, and null-rate anomalies (`list[AnomalyResult]`) | `asset_id` (optional), `anomalous_only` (default `false`) |

### 4. Diagnose — Incidents & RCA

| Method | Endpoint | Purpose | Body |
|--------|----------|---------|------|
| `POST` | `/api/v1/incidents/inject` | Inject deterministic incident, run diagnosis, create `pending` governance finding | `incident_type`: `upstream_staleness` \| `volume_drop` \| `schema_drift`<br>`target_asset_id`: e.g. `"raw_orders_db"`<br>`description`: non-empty string |
| `GET` | `/api/v1/incidents` | List active incidents (`list[ActiveIncident]`) | — |
| `GET` | `/api/v1/incidents/{incident_id}/diagnosis` | Retrieve stored `DiagnosisResponse` | — |
| `POST` | `/api/v1/incidents/reset` | Clear incidents and re-seed healthy baseline estate | — |

### 5. Purpose-Aware Trust Assessment

| Method | Endpoint | Purpose | Query Params |
|--------|----------|---------|--------------|
| `GET` | `/api/v1/trust/{asset_id}` | Evaluate trust score for one use case (`TrustAssessmentResponse`) | `intended_use` (default `executive_financial_reporting`): `executive_financial_reporting` \| `ml_model_training` \| `internal_exploratory_analysis` |
| `GET` | `/api/v1/trust/{asset_id}/compare` | Compare trust across all 3 intended uses (`list[TrustAssessmentResponse]`) | — |

### 6. Review — Governance & Audit Trail

| Method | Endpoint | Purpose | Query Params / Body |
|--------|----------|---------|---------------------|
| `GET` | `/api/v1/governance/findings` | List findings (`list[SuggestedFinding]`) | `asset_id`, `status` (`pending` \| `approved` \| `rejected` \| `needs_review`), `finding_type` |
| `GET` | `/api/v1/governance/findings/{finding_id}` | Get finding detail (`SuggestedFinding`) | — |
| `POST` | `/api/v1/governance/findings/{finding_id}/review` | Submit human review (`GovernanceReviewRecord`) | Body: `decision` (`approved` \| `rejected` \| `needs_review`), `reviewer_name` (non-empty), `note` (non-empty) |
| `GET` | `/api/v1/governance/audit-log` | Newest-first audit trail (`list[AuditLogEntry]`) | `asset_id` (exact), `action` (exact), `actor` (case-insensitive substring), `finding_id` (exact), `limit` (default `100`, `1–1000`) |

---

## Sample JSON Payloads (Matching Actual Pydantic Schemas)

### Seeded Asset IDs

`raw_orders_db` → `stg_order_events` → `fact_daily_revenue` → `exec_finance_dashboard` & `ml_churn_features`

### `POST /api/v1/incidents/inject`

**Request:**
```json
{
  "incident_type": "upstream_staleness",
  "target_asset_id": "raw_orders_db",
  "description": "CDC pipeline failure causing data staleness"
}
```

**Response shape:**
```json
{
  "incident": {
    "incident_id": "inc_20261223_083000",
    "incident_type": "upstream_staleness",
    "target_asset_id": "raw_orders_db",
    "description": "CDC pipeline failure causing data staleness",
    "injected_at": "2026-12-23T08:30:00.123456Z",
    "resolved_at": null,
    "is_active": true
  },
  "diagnosis": {
    "incident_id": "inc_20261223_083000",
    "incident_type": "upstream_staleness",
    "target_asset_id": "raw_orders_db",
    "root_cause_candidates": [
      {
        "asset_id": "raw_orders_db",
        "display_name": "Raw Orders Database",
        "plausibility_rank": 1,
        "confidence_score": 0.95,
        "evidence": [
          "Downstream pipeline 'ingest_orders_cdc' (to stg_order_events) failed at 2026-12-23 05:30 UTC",
          "Freshness anomaly (critical): Data is 210 minutes stale (expected refresh every 15 minutes; 14.0x baseline)."
        ],
        "uncertainty_note": "This is a plausible evidence-supported explanation based on observed signals, pipeline execution history, and lineage topology, not definitive proof of causality.",
        "reasoning": "Ranked #1 (reported incident target, outgoing pipeline failure/warning observed, 1 anomaly signal(s) detected, earliest anomalous node in dependency chain) supported by 2 evidence item(s) for upstream_staleness incident inc_20261223_083000."
      }
    ],
    "impacted_assets": [
      {
        "asset_id": "stg_order_events",
        "display_name": "Staged Order Events",
        "impact_type": "direct",
        "severity": "high",
        "explanation": "Direct downstream table via lineage (raw_orders_db -> stg_order_events); may display or consume stale data until upstream refresh recovers."
      },
      {
        "asset_id": "exec_finance_dashboard",
        "display_name": "Executive Finance Dashboard",
        "impact_type": "indirect_downstream",
        "severity": "critical",
        "explanation": "Executive/reporting asset (dashboard) via lineage (raw_orders_db -> stg_order_events -> fact_daily_revenue -> exec_finance_dashboard); may display or consume stale data until upstream refresh recovers."
      }
    ],
    "diagnosed_at": "2026-12-23T08:30:00.123456Z"
  },
  "created_finding_id": "finding_incident_inc_20261223_083000_20261223083000"
}
```

### `GET /api/v1/trust/{asset_id}?intended_use=executive_financial_reporting`

**Response shape (`TrustAssessmentResponse`):**
```json
{
  "asset_id": "exec_finance_dashboard",
  "display_name": "Executive Finance Dashboard",
  "intended_use": "executive_financial_reporting",
  "trust_score": 0.25,
  "dimensions": {
    "freshness": 0.1653,
    "quality": 0.95,
    "lineage_provenance": 0.75,
    "governance_status": 0.8
  },
  "active_incidents_count": 1,
  "explanation": "Trust score (0.25) degraded for executive_financial_reporting due to 1 active incident(s). Dimension breakdown: freshness=0.17 (weight 35%), quality=0.95 (weight 20%), lineage_provenance=0.75 (weight 15%), governance_status=0.80 (weight 30%). Estimated score without active incidents: 0.89.",
  "trust_score_before_incidents": 0.89
}
```

*(Note: sample JSON values above are illustrative; live `demo_rehearsal.py` output on 2026-12-25 returned `0.968` healthy baseline on `exec_finance_dashboard`, degrading to `0.288` for `executive_financial_reporting`, `0.468` for `ml_model_training`, and `0.682` for `internal_exploratory_analysis`.)*

### `POST /api/v1/governance/findings/{finding_id}/review`

**Request (`GovernanceReviewRequest`):**
```json
{
  "decision": "approved",
  "reviewer_name": "Priya Deshmukh",
  "note": "Confirmed upstream CDC failure caused staleness; ops team notified."
}
```
> Valid `decision` values are **`approved`**, **`rejected`**, **`needs_review`** (NOT `approve`/`reject`/`pending`). Blank/whitespace `reviewer_name` or `note`, or `decision: "pending"`, returns `422 Unprocessable Entity`.

**Response (`GovernanceReviewRecord`):**
```json
{
  "finding_id": "finding_incident_inc_20261223_083000_20261223083000",
  "asset_id": "exec_finance_dashboard",
  "finding_type": "quality_alert",
  "title": "Active upstream_staleness incident affecting exec_finance_dashboard",
  "status": "approved",
  "reviewed_at": "2026-12-23T08:35:00.123456Z",
  "reviewed_by": "Priya Deshmukh",
  "review_note": "Confirmed upstream CDC failure caused staleness; ops team notified."
}
```

---

## Trust Scoring Rules (`ML/subrav_engine.py` + `app/routers/trust.py`)

### Governance → Trust Feedback Loop
- `pending`: `-0.20` on `governance_status`
- `needs_review`: `-0.10` on `governance_status`
- `approved` / `rejected`: `0.00` (clamped to `[0.0, 1.0]`)

### Purpose-Aware Weighting & Incident Multipliers

| Intended Use | Freshness | Quality | Lineage / Provenance | Governance | Incident Multiplier |
|--------------|-----------|---------|----------------------|------------|---------------------|
| `executive_financial_reporting` | 35% | 20% | 15% | 30% | `0.48` |
| `ml_model_training` | 20% | 40% | 25% | 15% | `0.65` |
| `internal_exploratory_analysis` | 20% | 30% | 30% | 20% | `0.97` |

- `lineage_provenance` is `0.85` when healthy, degrading to `max(0.45, 0.85 - 0.10 * active_incidents_count)` during active incidents.
- `freshness` uses smooth exponential decay `exp(-0.9 * (actual - expected) / expected)` when `actual > expected`.

---

## For Neel (Database Implementation — `BaseRepository` Signatures)

All **25** abstract methods in `backend/app/repositories/base.py` are **`async def`**:

- **Assets (4):** `list_assets()`, `get_asset(asset_id)`, `create_asset(asset)`, `update_asset(asset_id, asset)`
- **Lineage (4):** `get_lineage_graph(asset_id, depth_upstream=2, depth_downstream=2)`, `get_full_lineage_graph()`, `add_lineage_edge(...)`, `update_lineage_edge_status(from_asset_id, to_asset_id, last_run_status, last_run_at)`
- **Observability (4):** `create_baseline(baseline)`, `get_baseline(asset_id)`, `record_observation(observation)`, `get_observations(asset_id, limit=100)`
- **Incidents & Diagnosis (6):** `inject_incident(request)`, `get_incident(incident_id)`, `list_active_incidents()`, `resolve_incident(incident_id)`, `store_diagnosis(diagnosis)`, `get_diagnosis(incident_id)`
- **Governance & Audit (6):** `create_finding(finding)`, `get_finding(finding_id)`, `list_findings(asset_id=None, status=None)`, `review_finding(finding_id, review)`, `add_audit_log_entry(entry)`, `get_audit_log(asset_id=None, action=None, actor=None, finding_id=None, limit=100)`
- **Admin (1):** `reset_all_state()`

See [`DB_CONTRACT_FOR_NEEL.md`](./DB_CONTRACT_FOR_NEEL.md) for the canonical 13-table `ACM_Schema_2` mapping and pivot logic.

---

## Testing Commands

```powershell
# Backend tests (49 tests across 5 files)
cd backend
.\.venv\Scripts\python.exe -m pytest tests -v

# ML unit tests (6 tests)
cd ..
.\backend\.venv\Scripts\python.exe -m pytest ML/tests -v
```

Backend test breakdown:
- `test_catalog_and_lineage.py`: `12` tests
- `test_incidents_and_trust.py`: `8` tests
- `test_governance_and_e2e.py`: `14` tests
- `test_audit_log_filtering.py`: `5` tests
- `test_metadata_ingestion.py`: `10` tests
