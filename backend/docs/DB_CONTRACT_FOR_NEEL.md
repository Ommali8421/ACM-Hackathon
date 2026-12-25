# Database Contract for Neel

## Overview

This document specifies the database schema and Repository implementation requirements for the SQL backend (`STORAGE_BACKEND=sql`).

> **Canonical Schema Notice:** Use the **13-table `ACM_Schema_2` mapping guide** below (Section: *Neel's ACM_Schema_2 → BaseRepository Mapping Guide*) as the source of truth when writing SQLAlchemy models and DDL. The initial 11-table table list immediately below is kept for legacy reference only.

**Your Responsibility:**
- Design SQLAlchemy ORM models matching the 13-table `ACM_Schema_2` schema
- Implement `SQLRepository` (inheriting from `BaseRepository` in `backend/app/repositories/base.py`, **25 `async def` abstract methods**)
- Configure `STORAGE_BACKEND=sql` environment variable wiring in `backend/app/dependencies.py`
- Set up Alembic migrations
- Configure Docker/docker-compose for PostgreSQL or SQLite

**Om's Responsibility:**
- FastAPI routes and business logic (already depend on abstract `BaseRepository`)
- API contracts (Pydantic schemas in `backend/app/schemas/`)

---

## Legacy Reference Table List (11 Tables — Superseded by ACM_Schema_2 Below)

### 1. `data_assets`

Stores metadata for all data assets in the catalog.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `asset_id` | VARCHAR(255) | PRIMARY KEY | Unique asset identifier (e.g., "warehouse.orders") |
| `asset_type` | VARCHAR(50) | NOT NULL | Asset type: table, view, file, stream |
| `display_name` | VARCHAR(255) | NOT NULL | Human-readable display name |
| `description` | TEXT | NULL | Asset description |
| `owner` | VARCHAR(255) | NULL | Asset owner or team |
| `tags` | JSON | NOT NULL DEFAULT '[]' | Classification tags (array of strings) |
| `sensitivity_level` | VARCHAR(50) | NULL | Data sensitivity: public, internal, confidential, restricted |
| `created_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Asset creation timestamp (UTC) |
| `updated_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Last metadata update timestamp (UTC) |
| `last_accessed_at` | TIMESTAMP WITH TIME ZONE | NULL | Last access timestamp (UTC) |

---

### 2. `asset_columns`

Stores column schemas for data assets.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Auto-increment ID |
| `asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Parent asset |
| `column_name` | VARCHAR(255) | NOT NULL | Column name |
| `data_type` | VARCHAR(100) | NOT NULL | Data type (e.g., VARCHAR, INTEGER) |
| `is_nullable` | BOOLEAN | NOT NULL DEFAULT TRUE | Whether column allows NULL |
| `is_primary_key` | BOOLEAN | NOT NULL DEFAULT FALSE | Whether column is PK |
| `description` | TEXT | NULL | Column description |

**Index:** `(asset_id, column_name)`

---

### 3. `business_terms`

Stores business glossary terms linked to assets.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Auto-increment ID |
| `asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Related asset |
| `term` | VARCHAR(255) | NOT NULL | Business term name |
| `definition` | TEXT | NOT NULL | Term definition |
| `steward` | VARCHAR(255) | NULL | Data steward |

**Index:** `(asset_id)`

---

### 4. `governance_rules`

Stores governance rules applied to assets.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `rule_id` | VARCHAR(255) | PRIMARY KEY | Unique rule identifier |
| `asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Related asset |
| `rule_type` | VARCHAR(100) | NOT NULL | Rule type (retention, encryption, masking) |
| `description` | TEXT | NOT NULL | Rule description |
| `is_compliant` | BOOLEAN | NOT NULL DEFAULT TRUE | Current compliance status |

**Index:** `(asset_id)`

---

### 5. `lineage_edges`

Stores lineage dependencies between assets.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Auto-increment ID |
| `from_asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Source (upstream) asset |
| `to_asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Target (downstream) asset |
| `pipeline_name` | VARCHAR(255) | NULL | ETL/pipeline job name |
| `pipeline_schedule` | VARCHAR(100) | NULL | Pipeline schedule (e.g., cron expression) |
| `last_run_status` | VARCHAR(50) | NULL | Last run status: success, failed, running |
| `last_run_at` | TIMESTAMP WITH TIME ZONE | NULL | Last run timestamp (UTC) |

**Unique Constraint:** `(from_asset_id, to_asset_id)`

---

### 6. `quality_baselines`

Stores expected quality signal baselines for assets.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `asset_id` | VARCHAR(255) | PRIMARY KEY, FOREIGN KEY → data_assets.asset_id | Asset identifier |
| `expected_refresh_interval_minutes` | INTEGER | NULL | Expected refresh interval (minutes) |
| `expected_row_count_min` | INTEGER | NULL | Minimum expected row count |
| `expected_row_count_max` | INTEGER | NULL | Maximum expected row count |
| `expected_column_count` | INTEGER | NULL | Expected column count |
| `expected_column_names` | JSON | NOT NULL DEFAULT '[]' | Expected column names (array) |
| `expected_null_rate_max` | FLOAT | NULL | Maximum acceptable null rate |
| `created_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Baseline creation timestamp (UTC) |
| `updated_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Last update timestamp (UTC) |

---

### 7. `quality_observations`

Stores observed quality signals at points in time.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Auto-increment ID |
| `asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Asset identifier |
| `observed_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Observation timestamp (UTC) |
| `freshness_lag_minutes` | INTEGER | NULL | Minutes since last refresh |
| `row_count` | INTEGER | NULL | Observed row count |
| `schema_drift` | BOOLEAN | NOT NULL DEFAULT FALSE | Schema drift detected |
| `actual_column_count` | INTEGER | NULL | Actual column count |
| `actual_column_names` | JSON | NOT NULL DEFAULT '[]' | Actual column names (array) |
| `null_rate` | FLOAT | NULL | Observed null rate |

**Index:** `(asset_id, observed_at DESC)`

---

### 8. `incidents`

Stores injected incidents.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `incident_id` | VARCHAR(255) | PRIMARY KEY | Unique incident identifier |
| `incident_type` | VARCHAR(50) | NOT NULL | Incident type: upstream_staleness, volume_drop, schema_drift |
| `target_asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Asset where incident originated |
| `description` | TEXT | NOT NULL | Incident description |
| `injected_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Injection timestamp (UTC) |
| `resolved_at` | TIMESTAMP WITH TIME ZONE | NULL | Resolution timestamp (UTC) |
| `is_active` | BOOLEAN | NOT NULL DEFAULT TRUE | Whether incident is active |

**Index:** `(is_active)`

---

### 9. `diagnoses`

Stores diagnosis results (for audit/retrieval).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Auto-increment ID |
| `incident_id` | VARCHAR(255) | FOREIGN KEY → incidents.incident_id, NOT NULL | Related incident |
| `diagnosis_data` | JSON | NOT NULL | Full DiagnosisResponse as JSON |
| `diagnosed_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Diagnosis timestamp (UTC) |

**Index:** `(incident_id)`

---

### 10. `governance_findings`

Stores AI-suggested governance findings.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `finding_id` | VARCHAR(255) | PRIMARY KEY | Unique finding identifier |
| `asset_id` | VARCHAR(255) | FOREIGN KEY → data_assets.asset_id, NOT NULL | Related asset |
| `finding_type` | VARCHAR(100) | NOT NULL | Type: quality_alert, ownership_gap, pii_classification, semantic_tag |
| `severity` | VARCHAR(50) | NOT NULL | Severity: info, warning, critical |
| `title` | VARCHAR(500) | NOT NULL | Short finding title |
| `description` | TEXT | NOT NULL | Detailed description |
| `suggested_action` | TEXT | NOT NULL | Suggested remediation |
| `status` | VARCHAR(50) | NOT NULL DEFAULT 'pending' | Status: pending, approved, rejected, needs_review |
| `detected_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Detection timestamp (UTC) |
| `reviewed_at` | TIMESTAMP WITH TIME ZONE | NULL | Review timestamp (UTC) |
| `reviewed_by` | VARCHAR(255) | NULL | Reviewer name |
| `review_note` | TEXT | NULL | Reviewer's note |

**Index:** `(asset_id, status)`

---

### 11. `audit_log`

Stores governance audit trail.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `entry_id` | VARCHAR(255) | PRIMARY KEY | Unique entry identifier |
| `action` | VARCHAR(100) | NOT NULL | Action: finding_created, finding_reviewed, rule_updated |
| `actor` | VARCHAR(255) | NOT NULL | Who performed the action |
| `asset_id` | VARCHAR(255) | NULL, FOREIGN KEY → data_assets.asset_id | Related asset (if applicable) |
| `finding_id` | VARCHAR(255) | NULL, FOREIGN KEY → governance_findings.finding_id | Related finding (if applicable) |
| `details` | TEXT | NOT NULL | Action description |
| `timestamp` | TIMESTAMP WITH TIME ZONE | NOT NULL | Action timestamp (UTC) |

**Index:** `(timestamp DESC)`

---

## Neel's ACM_Schema_2 → BaseRepository Mapping Guide

**COMPREHENSIVE MAPPING FOR ALL 13 TABLES**

This section maps your existing 13-table PostgreSQL schema (`ACM_Schema_2`) to Om's Pydantic models and `BaseRepository` methods. All foreign keys reference the `id` (UUID PK) columns, and all relations are **1 : 0..N** (one-to-many).

### Quick Reference: ACM_Schema_2 Tables

1. **ASSETS** - Core asset metadata (5 columns need additions before DDL)
2. **PIPELINE_RUNS** - ETL execution logs (maps to LineageEdge status via LATERAL join)
3. **INCIDENTS** - Injected incident records (needs `target_asset_id` FK)
4. **LINEAGE_EDGES** - Upstream/downstream dependencies (needs `pipeline_schedule` column)
5. **ASSET_BASELINES** - Quality baselines (normalized vertical → pivot to horizontal Pydantic)
6. **OBSERVATIONS** - Quality observations (normalized vertical → pivot to horizontal Pydantic)
7. **PIPELINE_RUN_ASSETS** - Join table (not currently mapped; future extension)
8. **ROOT_CAUSE_CANDIDATES** - RCA results per incident (remove duplicate `id` row in ER diagram)
9. **INCIDENT_ASSETS** - Impacted assets per incident
10. **TRUST_ASSESSMENTS** - Trust score audit trail (optional; computed on-the-fly by default)
11. **GOVERNANCE_FINDINGS** - AI-suggested findings (needs 3 columns: `title`, `description`, `severity`)
12. **GOVERNANCE_REVIEWS** - Human review decisions (1:0..1 with GOVERNANCE_FINDINGS)
13. **AUDIT_LOGS** - Governance audit trail (needs 3 columns: `actor`, `asset_id`, `finding_id`)

### Required Schema Additions to ACM_Schema_2

Before writing DDL, add these 5 enhancements:

#### 1. `ASSETS` Table Additions

```sql
ALTER TABLE ASSETS ADD COLUMN asset_key VARCHAR(255) UNIQUE NOT NULL;  -- e.g., 'raw_orders_db'
ALTER TABLE ASSETS ADD COLUMN tags JSONB DEFAULT '[]';
ALTER TABLE ASSETS ADD COLUMN governance_rules JSONB DEFAULT '[]';
ALTER TABLE ASSETS ADD COLUMN sensitivity_level VARCHAR(50);  -- 'public', 'internal', 'confidential', 'restricted'
ALTER TABLE ASSETS RENAME COLUMN business_term TO business_terms;  -- Change to plural, store as JSONB array
ALTER TABLE ASSETS ALTER COLUMN business_terms TYPE JSONB USING business_terms::jsonb;
```

**Mapping:** `asset_key` maps to `AssetDetail.asset_id` (our primary identifier). Neel's `ASSETS.id` (UUID) is internal SQL PK only.

#### 2. `INCIDENTS` Table Addition

```sql
ALTER TABLE INCIDENTS ADD COLUMN target_asset_id UUID REFERENCES ASSETS(id) NOT NULL;
```

**Mapping:** `target_asset_id` maps to `ActiveIncident.target_asset_id` (the asset where the incident originated).

#### 3. `AUDIT_LOGS` Table Additions

```sql
ALTER TABLE AUDIT_LOGS ADD COLUMN actor VARCHAR(255) NOT NULL;
ALTER TABLE AUDIT_LOGS ADD COLUMN asset_id UUID REFERENCES ASSETS(id);  -- Nullable (0..1)
ALTER TABLE AUDIT_LOGS ADD COLUMN finding_id UUID REFERENCES GOVERNANCE_FINDINGS(id);  -- Nullable (0..1)
```

**Mapping:** `actor`, `asset_id`, `finding_id` map directly to `AuditLogEntry` fields. `review_id` is already nullable.

**Updated `get_audit_log()` Filters:**
```python
async def get_audit_log(
    self,
    asset_id: str | None = None,      # Exact match on ASSETS.asset_key (via FK)
    action: str | None = None,         # Exact match on AUDIT_LOGS.action
    actor: str | None = None,          # Case-insensitive substring on AUDIT_LOGS.actor (use ILIKE)
    finding_id: str | None = None,     # Exact match on GOVERNANCE_FINDINGS finding_id via FK
    limit: int = 100
) -> list[AuditLogEntry]:
```

**SQL Example:**
```sql
SELECT al.*, a.asset_key, gf.finding_id
FROM AUDIT_LOGS al
LEFT JOIN ASSETS a ON al.asset_id = a.id
LEFT JOIN GOVERNANCE_FINDINGS gf ON al.finding_id = gf.id
WHERE (a.asset_key = :asset_id OR :asset_id IS NULL)
  AND (al.action = :action OR :action IS NULL)
  AND (al.actor ILIKE '%' || :actor || '%' OR :actor IS NULL)
  AND (gf.finding_id = :finding_id OR :finding_id IS NULL)
ORDER BY al.created_at DESC
LIMIT :limit;
```

#### 4. `GOVERNANCE_FINDINGS` Table Additions

```sql
ALTER TABLE GOVERNANCE_FINDINGS ADD COLUMN title VARCHAR(500) NOT NULL DEFAULT 'Untitled Finding';
ALTER TABLE GOVERNANCE_FINDINGS ADD COLUMN description TEXT NOT NULL DEFAULT '';
ALTER TABLE GOVERNANCE_FINDINGS ADD COLUMN severity VARCHAR(50) NOT NULL DEFAULT 'info';  -- 'info', 'warning', 'critical'
```

**Mapping:** These map directly to `SuggestedFinding.title`, `.description`, `.severity`. Existing `recommendation` maps to `suggested_action`.

#### 5. `LINEAGE_EDGES` Table Addition

```sql
ALTER TABLE LINEAGE_EDGES ADD COLUMN pipeline_schedule VARCHAR(100);  -- e.g., '0 2 * * *' (cron)
```

**Mapping:** `pipeline_schedule` maps to `LineageEdge.pipeline_schedule`. Derive `last_run_status` and `last_run_at` by joining the latest `PIPELINE_RUNS` row:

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

---

### Critical: 5 Nullable (0..1) Foreign Keys

These FKs MUST be nullable in SQL to match our business logic:

| Table | Column | Reason |
|-------|--------|--------|
| `OBSERVATIONS` | `incident_id` | Observations exist before incidents are injected |
| `TRUST_ASSESSMENTS` | `incident_id` | Pre-incident baseline trust assessments have no incident |
| `GOVERNANCE_FINDINGS` | `incident_id` | Findings can be created independently of incidents |
| `AUDIT_LOGS` | `review_id` | Audit entries for `finding_created`, `asset_ingested`, `incident_injected` have no review |
| `ROOT_CAUSE_CANDIDATES` | `pipeline_run_id` | Some RCA candidates reference upstream staleness, not specific runs |

**SQLAlchemy Example:**
```python
incident_id = Column(UUID(as_uuid=True), ForeignKey('incidents.id'), nullable=True)
```

---

### Table-by-Table Mapping (13 Tables)

#### 1. `ASSETS` → `AssetDetail` / `AssetSummary`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `asset_key` (VARCHAR UNIQUE) | `asset_id` | **Primary business identifier** |
| `name` | `display_name` | Human-readable name |
| `asset_type` | `asset_type` | table, view, file, stream |
| `owner` | `owner` | Team or individual |
| `description` | `description` | Nullable text |
| `business_terms` (JSONB) | `business_terms: list[BusinessTerm]` | Store as JSON array |
| `technical_schema` (JSONB) | `schema_columns: list[ColumnSchema]` | Store as JSON array |
| `tags` (JSONB) | `tags: list[str]` | Classification tags |
| `governance_rules` (JSONB) | `governance_rules: list[GovernanceRule]` | Store as JSON array |
| `governance_status` | (derived) | Calculate from pending findings count |
| `sensitivity_level` | `sensitivity_level` | public, internal, confidential, restricted |
| `created_at` | `created_at` | UTC timestamp |
| `updated_at` | `updated_at` | UTC timestamp |

**BaseRepository Methods:**
- `list_assets()` → SELECT all, convert to `AssetSummary`
- `get_asset(asset_id)` → SELECT WHERE `asset_key = :asset_id`, convert to `AssetDetail`
- `create_asset(asset)` → INSERT with `asset_key = asset.asset_id`
- `update_asset(asset_id, asset)` → UPDATE WHERE `asset_key = :asset_id`

---

#### 2. `PIPELINE_RUNS` → `LineageEdge.last_run_status/last_run_at`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `pipeline_name` | (join key) | Join to `LINEAGE_EDGES.pipeline_name` |
| `status` | `LineageEdge.last_run_status` | Via LATERAL join (latest run) |
| `rows_written` | (not mapped) | Future extension |
| `error_message` | (not mapped) | Future extension |
| `run_at` | `LineageEdge.last_run_at` | Via LATERAL join (latest run) |

**BaseRepository Methods:**
- `update_lineage_edge_status(from_asset_id, to_asset_id, last_run_status, last_run_at)` → INSERT new `PIPELINE_RUNS` row for the edge's `pipeline_name`

---

#### 3. `INCIDENTS` → `ActiveIncident`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `incident_type` | `incident_type` | upstream_staleness, volume_drop, schema_drift |
| `target_asset_id` (UUID FK) | `target_asset_id` (via `asset_key`) | Join to ASSETS.id, return asset_key |
| `status` | (derived from `is_active`) | Map 'active' ↔ True, 'resolved' ↔ False |
| `description` | `description` | Text description |
| `injected_at` | `injected_at` | UTC timestamp |
| `detected_at` | (not used) | We use `injected_at` only |
| `resolved_at` | `resolved_at` | Nullable UTC timestamp |

**Computed Field:**
- `is_active = (resolved_at IS NULL)`

**BaseRepository Methods:**
- `inject_incident(request)` → INSERT with `target_asset_id = (SELECT id FROM ASSETS WHERE asset_key = request.target_asset_id)`
- `get_incident(incident_id)` → SELECT with JOIN to get `target_asset_id` as asset_key
- `list_active_incidents()` → SELECT WHERE `resolved_at IS NULL`
- `resolve_incident(incident_id)` → UPDATE SET `resolved_at = NOW()`

---

#### 4. `LINEAGE_EDGES` → `LineageEdge`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `upstream_asset_id` (UUID FK) | `from_asset_id` (via `asset_key`) | Join to ASSETS.id, return asset_key |
| `downstream_asset_id` (UUID FK) | `to_asset_id` (via `asset_key`) | Join to ASSETS.id, return asset_key |
| `pipeline_name` | `pipeline_name` | ETL/pipeline job name |
| `pipeline_schedule` | `pipeline_schedule` | Cron expression (e.g., '0 2 * * *') |
| `created_at` | (not mapped) | For audit only |
| (derived via LATERAL join) | `last_run_status` | From latest PIPELINE_RUNS row |
| (derived via LATERAL join) | `last_run_at` | From latest PIPELINE_RUNS row |

**Unique Constraint:** `(upstream_asset_id, downstream_asset_id)`

**BaseRepository Methods:**
- `add_lineage_edge(from_asset_id, to_asset_id, ...)` → INSERT with FK resolution
- `get_lineage_graph(asset_id, depth_upstream, depth_downstream)` → Recursive CTE for BFS traversal
- `get_full_lineage_graph()` → SELECT all edges + all assets as `LineageNode`

---

#### 5. `ASSET_BASELINES` → `QualitySignalBaseline`

**Neel's Schema (Normalized Vertical):**
| Column | Description |
|--------|-------------|
| `id` (UUID PK) | Auto-generated (remove duplicate in ER diagram) |
| `asset_id` (UUID FK) | References ASSETS.id |
| `metric_type` (VARCHAR) | 'freshness', 'row_count', 'column_count', 'null_rate', 'column_names' |
| `baseline_value` (JSONB) | Varies by metric_type |
| `tolerance_pct` (DECIMAL) | Acceptable deviation (e.g., 10.0 = ±10%) |
| `recorded_at` | Timestamp |

**Om's Schema (Grouped Horizontal Pydantic):**
```python
class QualitySignalBaseline(BaseModel):
    asset_id: str
    expected_refresh_interval_minutes: int | None
    expected_row_count_min: int | None
    expected_row_count_max: int | None
    expected_column_count: int | None
    expected_column_names: list[str]
    expected_null_rate_max: float | None
    created_at: datetime
    updated_at: datetime
```

**SQLRepository Pivot Logic:**
```python
async def get_baseline(self, asset_id: str) -> QualitySignalBaseline | None:
    asset_uuid = self._get_asset_uuid(asset_id)  # Resolve asset_key → UUID
    rows = self.db.query(AssetBaseline).filter_by(asset_id=asset_uuid).all()
    
    if not rows:
        return None
    
    # Pivot vertical rows into horizontal Pydantic model
    baseline_dict = {"asset_id": asset_id}
    
    for row in rows:
        if row.metric_type == "freshness":
            baseline_dict["expected_refresh_interval_minutes"] = row.baseline_value.get("interval_minutes")
        elif row.metric_type == "row_count":
            baseline_dict["expected_row_count_min"] = row.baseline_value.get("min")
            baseline_dict["expected_row_count_max"] = row.baseline_value.get("max")
        elif row.metric_type == "column_count":
            baseline_dict["expected_column_count"] = row.baseline_value.get("count")
        elif row.metric_type == "column_names":
            baseline_dict["expected_column_names"] = row.baseline_value.get("names", [])
        elif row.metric_type == "null_rate":
            baseline_dict["expected_null_rate_max"] = row.baseline_value.get("max_rate")
    
    baseline_dict["created_at"] = min(r.recorded_at for r in rows)
    baseline_dict["updated_at"] = max(r.recorded_at for r in rows)
    
    return QualitySignalBaseline(**baseline_dict)
```

**Reverse Pivot (create_baseline):**
```python
async def create_baseline(self, baseline: QualitySignalBaseline) -> QualitySignalBaseline:
    asset_uuid = self._get_asset_uuid(baseline.asset_id)
    
    # Delete existing baselines for this asset
    self.db.query(AssetBaseline).filter_by(asset_id=asset_uuid).delete()
    
    # Insert vertical rows
    if baseline.expected_refresh_interval_minutes:
        self.db.add(AssetBaseline(
            asset_id=asset_uuid,
            metric_type="freshness",
            baseline_value={"interval_minutes": baseline.expected_refresh_interval_minutes},
            recorded_at=baseline.updated_at,
        ))
    
    if baseline.expected_row_count_min or baseline.expected_row_count_max:
        self.db.add(AssetBaseline(
            asset_id=asset_uuid,
            metric_type="row_count",
            baseline_value={"min": baseline.expected_row_count_min, "max": baseline.expected_row_count_max},
            recorded_at=baseline.updated_at,
        ))
    
    # ... (repeat for column_count, column_names, null_rate)
    
    self.db.commit()
    return baseline
```

---

#### 6. `OBSERVATIONS` → `QualitySignalObservation`

**Same pivot logic as ASSET_BASELINES:**

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `asset_id` (UUID FK) | `asset_id` (via asset_key) | Join to ASSETS |
| `signal_type` (VARCHAR) | (pivot key) | 'freshness', 'row_count', 'schema_drift', 'null_rate' |
| `observed_value` (JSONB) | Multiple fields | Pivot into `freshness_lag_minutes`, `row_count`, etc. |
| `baseline_value` (JSONB) | (not mapped) | We fetch baseline separately |
| `deviation_pct` (DECIMAL) | (compute in fallback_engine) | Not stored in Pydantic |
| `is_anomaly` (BOOLEAN) | (compute in fallback_engine) | Not stored in Pydantic |
| `severity` (VARCHAR) | (not mapped) | Computed by ML engine |
| `observed_at` | `observed_at` | UTC timestamp |
| `incident_id` (UUID FK, nullable) | (not mapped) | For future correlation |

**BaseRepository Methods:**
- `record_observation(observation)` → INSERT multiple vertical rows (one per signal type present)
- `get_observations(asset_id, limit)` → SELECT + pivot to list of `QualitySignalObservation`

---

#### 7. `PIPELINE_RUN_ASSETS` → (Not Currently Mapped)

Future extension for detailed pipeline lineage tracking. Not used in current API.

---

#### 8. `ROOT_CAUSE_CANDIDATES` → `RootCauseCandidate`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Remove duplicate in ER diagram |
| `incident_id` (UUID FK) | (internal only) | Grouped under `DiagnosisResponse.incident_id` |
| `candidate_asset_id` (UUID FK) | `asset_id` (via asset_key) | Join to ASSETS |
| `pipeline_run_id` (UUID FK, nullable) | (not mapped) | For future evidence linking |
| `rank` | `plausibility_rank` | 1 = most plausible |
| `confidence` | `confidence_score` | 0.0 to 1.0 |
| `evidence` (JSONB) | `evidence: list[str]` | JSON array of evidence strings |
| `uncertainty_note` (TEXT) | `uncertainty_note` | Required disclaimer |

**BaseRepository Methods:**
- `store_diagnosis(diagnosis)` → INSERT rows from `diagnosis.root_cause_candidates` list

---

#### 9. `INCIDENT_ASSETS` → `ImpactedAsset`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `incident_id` (UUID FK) | (internal only) | Grouped under `DiagnosisResponse.incident_id` |
| `asset_id` (UUID FK) | `asset_id` (via asset_key) | Join to ASSETS |
| `impact_type` | `impact_type` | 'direct', 'upstream', 'downstream' |
| `impact_severity` | (not mapped) | Future extension |
| `hop_distance` | (not mapped) | Future extension |

**BaseRepository Methods:**
- `store_diagnosis(diagnosis)` → INSERT rows from `diagnosis.impacted_assets` list

---

#### 10. `TRUST_ASSESSMENTS` → `TrustAssessmentResponse`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `asset_id` (UUID FK) | `asset_id` (via asset_key) | Join to ASSETS |
| `incident_id` (UUID FK, nullable) | (not stored) | Distinguish via `is_pre_incident` boolean |
| `intended_use` | `intended_use` | 'executive_financial_reporting', 'ml_model_training', 'internal_exploratory_analysis' |
| `trust_score` (DECIMAL) | `trust_score` | 0.0 to 1.0 |
| `trust_status` (VARCHAR) | (not mapped) | Derive from score (< 0.5 = 'degraded', >= 0.5 = 'healthy') |
| `dimensions` (JSONB) | `dimensions: TrustDimensionScore` | JSON object with freshness, quality, lineage_provenance, governance_status |
| `is_pre_incident` (BOOLEAN) | (derived) | True if `incident_id IS NULL` |
| `assessed_at` | `assessed_at` | UTC timestamp |

**BaseRepository Methods:**
- Not explicitly stored via BaseRepository (trust computed on-the-fly by fallback_engine)
- Future: `store_trust_assessment()` for audit trail

---

#### 11. `GOVERNANCE_FINDINGS` → `SuggestedFinding`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `asset_id` (UUID FK) | `asset_id` (via asset_key) | Join to ASSETS |
| `incident_id` (UUID FK, nullable) | (not mapped) | For future incident-triggered findings |
| `finding_type` | `finding_type` | 'quality_alert', 'ownership_gap', 'pii_classification', 'semantic_tag' |
| `title` | `title` | Short finding title |
| `description` | `description` | Detailed description |
| `severity` | `severity` | 'info', 'warning', 'critical' |
| `recommendation` (TEXT) | `suggested_action` | Remediation action |
| `confidence` (DECIMAL) | (not mapped) | For future ML confidence scoring |
| `evidence` (JSONB) | (not mapped) | For future evidence linking |
| `status` | `status: FindingStatus` | 'pending', 'approved', 'rejected', 'needs_review' |
| `created_at` | `detected_at` | UTC timestamp |

**Fields from GOVERNANCE_REVIEWS (1:0..1 relation):**
- `reviewed_at` → `SuggestedFinding.reviewed_at`
- `reviewed_by` → `SuggestedFinding.reviewed_by` (from `reviewer` column)
- `review_note` → `SuggestedFinding.review_note` (from `note` column)

**BaseRepository Methods:**
- `create_finding(finding)` → INSERT into GOVERNANCE_FINDINGS
- `get_finding(finding_id)` → SELECT with LEFT JOIN to GOVERNANCE_REVIEWS (latest review)
- `list_findings(asset_id, status)` → SELECT with LEFT JOIN to GOVERNANCE_REVIEWS
- `review_finding(finding_id, review)` → INSERT into GOVERNANCE_REVIEWS + UPDATE GOVERNANCE_FINDINGS.status

---

#### 12. `GOVERNANCE_REVIEWS` → Embedded in `SuggestedFinding`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `finding_id` (UUID FK) | (join key) | 1:0..1 relation to GOVERNANCE_FINDINGS |
| `reviewer` | `SuggestedFinding.reviewed_by` | Via LEFT JOIN |
| `decision` | `SuggestedFinding.status` | UPDATE GOVERNANCE_FINDINGS.status after review |
| `note` | `SuggestedFinding.review_note` | Via LEFT JOIN |
| `reviewed_at` | `SuggestedFinding.reviewed_at` | Via LEFT JOIN |

**Note:** Each finding can have multiple reviews (audit trail), but `SuggestedFinding` only exposes the **latest** review. For full audit trail, query `GOVERNANCE_REVIEWS` directly or via `AUDIT_LOGS`.

---

#### 13. `AUDIT_LOGS` → `AuditLogEntry`

| ACM_Schema_2 Column | Pydantic Field | Notes |
|---------------------|----------------|-------|
| `id` (UUID PK) | (internal only) | Not exposed in API |
| `review_id` (UUID FK, nullable) | (not mapped) | For linking to GOVERNANCE_REVIEWS |
| `action` | `action` | 'finding_created', 'finding_reviewed', 'incident_injected', 'asset_ingested' |
| `actor` | `actor` | Who performed the action (human or system) |
| `asset_id` (UUID FK, nullable) | `asset_id` (via asset_key) | Join to ASSETS |
| `finding_id` (UUID FK, nullable) | `finding_id` | Join to GOVERNANCE_FINDINGS |
| `details` (JSONB) | `details: str` | Store as JSON string in DB, return as plain text |
| `created_at` | `timestamp` | UTC timestamp |

**Missing Field:** `entry_id: str` → Generate as `'audit_' + uuid` or use string representation of UUID PK.

**BaseRepository Methods:**
- `add_audit_log_entry(entry)` → INSERT into AUDIT_LOGS
- `get_audit_log(asset_id, action, actor, finding_id, limit)` → SELECT with filters (see section 3 above)

---

### SQLAlchemy Helper: Resolve asset_key ↔ UUID

Since Neel's schema uses UUID PKs but our API uses string `asset_id` (asset_key), create a helper:

```python
def _get_asset_uuid(self, asset_id: str) -> uuid.UUID | None:
    """Resolve asset_key to internal UUID."""
    asset = self.db.query(Asset).filter_by(asset_key=asset_id).first()
    return asset.id if asset else None

def _get_asset_key(self, asset_uuid: uuid.UUID) -> str | None:
    """Resolve internal UUID to asset_key."""
    asset = self.db.query(Asset).filter_by(id=asset_uuid).first()
    return asset.asset_key if asset else None
```

---

## Repository Implementation Guide

### Step 1: Create SQLAlchemy Models

Create `backend/app/db/models.py` with SQLAlchemy ORM models matching the tables above.

```python
from sqlalchemy import Column, String, Integer, Boolean, Float, Text, ForeignKey, JSON, TIMESTAMP
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class DataAsset(Base):
    __tablename__ = "data_assets"
    asset_id = Column(String(255), primary_key=True)
    asset_type = Column(String(50), nullable=False)
    # ... (complete all columns)

# ... (define all other models)
```

### Step 2: Implement `SqlRepository`

Create `backend/app/repositories/sql_repository.py`:

```python
from sqlalchemy.orm import Session
from app.repositories.base import BaseRepository
from app.schemas.asset import AssetSummary, AssetDetail
# ... (import other schemas and ORM models)

class SqlRepository(BaseRepository):
    def __init__(self, db: Session):
        self.db = db
    
    async def list_assets(self) -> list[AssetSummary]:
        # Query data_assets table, convert ORM models to Pydantic
        assets_orm = self.db.query(DataAsset).all()
        return [AssetSummary.model_validate(a) for a in assets_orm]
    
    # ... (implement all 20+ methods from BaseRepository)
```

**Key Methods to Implement:**
- All **25 `async def` abstract methods** from `BaseRepository` (see `backend/app/repositories/base.py`)
- Use Pydantic's `model_validate()` to convert ORM models to Pydantic schemas
- Use `ConfigDict(from_attributes=True)` in schemas for ORM compatibility

**Additional Methods (Step 2 & 3 Updates):**
- `async def get_full_lineage_graph() -> LineageGraphResponse`: Return all nodes and edges in the data estate with `root_asset_id=""` or `"all"`
- `async def get_diagnosis(incident_id: str) -> DiagnosisResponse | None`: Retrieve stored diagnosis by incident_id
- `async def update_lineage_edge_status(from_asset_id: str, to_asset_id: str, last_run_status: str, last_run_at: datetime) -> LineageEdge | None`: Update pipeline execution status for existing edge

### Step 3: Configure Database Session

Create `backend/app/db/session.py`:

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### Step 4: Wire Up Dependency Injection

Update `backend/app/dependencies.py` (which currently raises `NotImplementedError` for `STORAGE_BACKEND=sql`):

```python
from app.config import settings
from app.repositories.base import BaseRepository
from app.repositories.memory import InMemoryRepository
from app.repositories.sql_repository import SqlRepository  # You implement
from app.db.session import get_db

_memory_repo: InMemoryRepository | None = None

def get_memory_repository() -> InMemoryRepository:
    global _memory_repo
    if _memory_repo is None:
        _memory_repo = InMemoryRepository()
    return _memory_repo

def get_repository() -> BaseRepository:
    if settings.storage_backend == "memory":
        return get_memory_repository()
    elif settings.storage_backend == "sql":
        db = next(get_db())
        return SqlRepository(db)
    else:
        raise ValueError(f"Unknown storage backend: {settings.storage_backend}")
```

### Step 5: Alembic Migrations

```bash
# Initialize Alembic
alembic init alembic

# Create initial migration
alembic revision --autogenerate -m "Initial schema"

# Run migration
alembic upgrade head
```

---

## Testing Your Implementation

```python
# Test script: backend/test_sql_repo.py
from app.repositories.sql_repository import SqlRepository
from app.schemas.asset import AssetDetail
from datetime import datetime, timezone

async def test_sql_repository():
    repo = SqlRepository(db_session)
    
    # Create asset
    asset = AssetDetail(
        asset_id="test.table",
        asset_type="table",
        display_name="Test Table",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    created = await repo.create_asset(asset)
    assert created.asset_id == "test.table"
    
    # List assets
    assets = await repo.list_assets()
    assert len(assets) > 0
    
    # ... (test all methods)
```

---

## Docker Setup

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_USER: data_trust
      POSTGRES_PASSWORD: dev_password
      POSTGRES_DB: data_trust
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  backend:
    build: ./backend
    environment:
      STORAGE_BACKEND: sql
      DATABASE_URL: postgresql://data_trust:dev_password@postgres:5432/data_trust
    ports:
      - "8000:8000"
    depends_on:
      - postgres

volumes:
  postgres_data:
```

---

## Handoff Checklist

- [ ] SQLAlchemy ORM models created for all 13 `ACM_Schema_2` tables (including the 5 column additions & 5 nullable FKs)
- [ ] `SqlRepository` implements all 25 `async def` `BaseRepository` methods (including `ASSET_BASELINES` / `OBSERVATIONS` pivot logic)
- [ ] Alembic migrations configured and tested
- [ ] `STORAGE_BACKEND=sql` environment variable wiring works in `backend/app/dependencies.py`
- [ ] Docker/docker-compose configured for PostgreSQL
- [ ] All routes work with both `memory` and `sql` backends
- [ ] Unit tests for `SqlRepository` pass

---

**Questions?** Contact Om for clarifications on API contracts or repository method requirements.
