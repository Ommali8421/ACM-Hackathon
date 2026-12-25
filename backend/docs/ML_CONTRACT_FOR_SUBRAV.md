# ML/Analytics Contract for Subrav

> **Status: ✅ IMPLEMENTED & INTEGRATED (`312c9ce`).**  
> Subrav's pure-Python + `numpy`/`pandas`/`scikit-learn` implementation lives in [`ML/subrav_engine.py`](../../ML/subrav_engine.py) with unit tests in [`ML/tests/test_ml_engine.py`](../../ML/tests/test_ml_engine.py) (`6` tests). `backend/app/ml/engine.py` and `backend/app/ml/interface.py` act as thin adapters re-exporting `ML.subrav_engine`.

## Overview

This document specifies the exact ML/Analytics function signatures and implementation contract for the pure-Python analytics module.

**Actual Seeded Estate IDs** (in `backend/app/data/seed_estate.py`):
`raw_orders_db` → `stg_order_events` → `fact_daily_revenue` → `exec_finance_dashboard` & `ml_churn_features`

*(Examples below use illustrative asset names such as `warehouse.orders` / `analytics.sales_summary`; the runtime estate uses the 5 IDs above.)*

**Strict Boundaries:**
- Pure Python + `numpy`, `pandas`, `scikit-learn` (`ML/requirements.txt`)
- Return Pydantic models from `backend/app/schemas/`
- Do NOT import FastAPI, SQLAlchemy, or database code

---

## Function 1: `detect_anomalies`

### Signature

```python
def detect_anomalies(
    asset_id: str,
    baseline: QualitySignalBaseline,
    recent_observations: list[QualitySignalObservation]
) -> list[AnomalyResult]:
```

### Input Example

```python
asset_id = "warehouse.orders"

baseline = QualitySignalBaseline(
    asset_id="warehouse.orders",
    expected_refresh_interval_minutes=60,  # Hourly refresh expected
    expected_row_count_min=10000,
    expected_row_count_max=15000,
    expected_column_count=10,
    expected_column_names=["order_id", "customer_id", "amount", "created_at"],
    expected_null_rate_max=0.05,  # Max 5% nulls
    created_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
    updated_at=datetime(2025, 1, 1, tzinfo=timezone.utc)
)

recent_observations = [
    QualitySignalObservation(
        asset_id="warehouse.orders",
        observed_at=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc),
        freshness_lag_minutes=360,  # 6 hours stale!
        row_count=8500,  # Below min
        schema_drift=False,
        actual_column_count=10,
        actual_column_names=["order_id", "customer_id", "amount", "created_at"],
        null_rate=0.12  # Above max
    )
]
```

### Expected Output

```python
[
    AnomalyResult(
        asset_id="warehouse.orders",
        signal_type="freshness",
        is_anomalous=True,
        severity="critical",
        expected_value="60 minutes",
        observed_value="360 minutes",
        explanation="Data is 6 hours stale (expected hourly refresh)",
        detected_at=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc)
    ),
    AnomalyResult(
        asset_id="warehouse.orders",
        signal_type="volume",
        is_anomalous=True,
        severity="warning",
        expected_value="10000-15000 rows",
        observed_value="8500 rows",
        explanation="Row count below expected minimum (8500 < 10000)",
        detected_at=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc)
    ),
    AnomalyResult(
        asset_id="warehouse.orders",
        signal_type="quality",
        is_anomalous=True,
        severity="warning",
        expected_value="null rate <= 5%",
        observed_value="12% null rate",
        explanation="Null rate exceeds acceptable threshold (12% > 5%)",
        detected_at=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc)
    )
]
```

### Implementation Strategy

1. Compare most recent observation's `freshness_lag_minutes` vs `expected_refresh_interval_minutes`
2. Compare `row_count` vs `expected_row_count_min/max`
3. Check if `schema_drift=True` or column count/names mismatch
4. Compare `null_rate` vs `expected_null_rate_max`
5. For each detected issue, create `AnomalyResult` with appropriate `severity`:
   - `critical`: Freshness > 2x expected, row count < 50% of min
   - `warning`: Freshness > expected but < 2x, row count outside range
   - `info`: Minor deviations

---

## Function 2: `rank_root_causes`

### Signature

```python
def rank_root_causes(
    incident_id: str,
    incident_type: IncidentType,
    target_asset_id: str,
    lineage_graph: LineageGraphResponse,
    baselines: dict[str, QualitySignalBaseline],
    recent_observations: dict[str, list[QualitySignalObservation]]
) -> list[RootCauseCandidate]:
```

### Input Example

```python
incident_id = "inc_001"
incident_type = IncidentType.upstream_staleness
target_asset_id = "analytics.sales_summary"

lineage_graph = LineageGraphResponse(
    root_asset_id="analytics.sales_summary",
    nodes=[
        LineageNode(asset_id="warehouse.orders", display_name="Orders Table", asset_type="table"),
        LineageNode(asset_id="warehouse.customers", display_name="Customers Table", asset_type="table"),
        LineageNode(asset_id="staging.orders_cleaned", display_name="Cleaned Orders", asset_type="table"),
        LineageNode(asset_id="analytics.sales_summary", display_name="Sales Summary", asset_type="view")
    ],
    edges=[
        LineageEdge(
            from_asset_id="warehouse.orders",
            to_asset_id="staging.orders_cleaned",
            pipeline_name="daily_orders_clean",
            last_run_status="failed",
            last_run_at=datetime(2025, 1, 15, 3, 14, tzinfo=timezone.utc)
        ),
        LineageEdge(
            from_asset_id="staging.orders_cleaned",
            to_asset_id="analytics.sales_summary",
            pipeline_name="sales_summary_refresh",
            last_run_status="success",
            last_run_at=datetime(2025, 1, 15, 8, 0, tzinfo=timezone.utc)
        )
    ],
    depth_upstream=2,
    depth_downstream=0
)

baselines = {
    "warehouse.orders": QualitySignalBaseline(
        asset_id="warehouse.orders",
        expected_refresh_interval_minutes=60,
        # ... other fields
    )
}

recent_observations = {
    "warehouse.orders": [
        QualitySignalObservation(
            asset_id="warehouse.orders",
            observed_at=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc),
            freshness_lag_minutes=360  # 6 hours stale
        )
    ]
}
```

### Expected Output

```python
[
    RootCauseCandidate(
        asset_id="warehouse.orders",
        display_name="Orders Table",
        plausibility_rank=1,
        confidence_score=0.87,
        evidence=[
            "Last refresh timestamp: 6 hours ago (expected: hourly)",
            "Upstream ETL job 'daily_orders_clean' failed at 03:14 UTC",
            "Direct upstream dependency of affected asset"
        ],
        uncertainty_note="This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality.",
        reasoning="warehouse.orders is the most likely root cause due to staleness (6h lag) and failed ETL pipeline, directly impacting downstream analytics.sales_summary."
    ),
    RootCauseCandidate(
        asset_id="staging.orders_cleaned",
        display_name="Cleaned Orders",
        plausibility_rank=2,
        confidence_score=0.65,
        evidence=[
            "Receives data from stale upstream source (warehouse.orders)",
            "Intermediate transformation layer in the lineage path"
        ],
        uncertainty_note="This is a plausible evidence-supported explanation based on observed signals, not definitive proof of causality.",
        reasoning="staging.orders_cleaned may be stale due to upstream failure, contributing to downstream staleness."
    )
]
```

### Implementation Strategy

1. **Traverse lineage upstream** from `target_asset_id`
2. **For each upstream asset:**
   - Run `detect_anomalies()` using its baseline and observations
   - Check edge `last_run_status` for pipeline failures
   - Calculate proximity to target (hop distance)
3. **Rank by combined score:**
   - Anomaly severity: critical > warning > info
   - Pipeline failures: weight heavily
   - Proximity: closer = higher rank
4. **Generate evidence items** (2-5 explicit pieces of evidence per candidate)
5. **CRITICAL:** Every candidate MUST include `uncertainty_note` stating this is plausible, not definitive

---

## Function 3: `propagate_downstream_impact`

### Signature

```python
def propagate_downstream_impact(
    target_asset_id: str,
    incident_type: IncidentType,
    lineage_graph: LineageGraphResponse
) -> list[ImpactedAsset]:
```

### Input Example

```python
target_asset_id = "warehouse.orders"
incident_type = IncidentType.upstream_staleness

lineage_graph = LineageGraphResponse(
    root_asset_id="warehouse.orders",
    nodes=[
        LineageNode(asset_id="warehouse.orders", display_name="Orders", asset_type="table"),
        LineageNode(asset_id="staging.orders_cleaned", display_name="Cleaned Orders", asset_type="table"),
        LineageNode(asset_id="analytics.sales_summary", display_name="Sales Summary", asset_type="view"),
        LineageNode(asset_id="reports.executive_dashboard", display_name="Executive Dashboard", asset_type="report")
    ],
    edges=[
        LineageEdge(from_asset_id="warehouse.orders", to_asset_id="staging.orders_cleaned"),
        LineageEdge(from_asset_id="staging.orders_cleaned", to_asset_id="analytics.sales_summary"),
        LineageEdge(from_asset_id="analytics.sales_summary", to_asset_id="reports.executive_dashboard")
    ],
    depth_upstream=0,
    depth_downstream=3
)
```

### Expected Output

```python
[
    ImpactedAsset(
        asset_id="staging.orders_cleaned",
        display_name="Cleaned Orders",
        impact_type="direct",
        severity="high",
        explanation="Direct downstream dependency of stale warehouse.orders; will not receive fresh data until upstream is refreshed."
    ),
    ImpactedAsset(
        asset_id="analytics.sales_summary",
        display_name="Sales Summary",
        impact_type="indirect_downstream",
        severity="high",
        explanation="Indirectly impacted via staging.orders_cleaned; sales metrics will be outdated."
    ),
    ImpactedAsset(
        asset_id="reports.executive_dashboard",
        display_name="Executive Dashboard",
        impact_type="indirect_downstream",
        severity="critical",
        explanation="Executive-facing report relying on stale sales data; may lead to incorrect business decisions."
    )
]
```

### Implementation Strategy

1. **Start from `target_asset_id`**
2. **Traverse downstream edges** (follow `to_asset_id`)
3. **Classify impact:**
   - **Direct:** Immediate downstream neighbors (1 hop)
   - **Indirect:** Further downstream (2+ hops)
4. **Assign severity:**
   - Direct: `high` or `critical`
   - Indirect (1 hop away): `high`
   - Indirect (2+ hops): `medium` (but escalate to `critical` if asset type is `report` or `dashboard`)
5. **Generate explanation** for each impacted asset

---

## Function 4: `evaluate_trust_for_purpose`

### Signature

```python
def evaluate_trust_for_purpose(
    asset_id: str,
    intended_use: IntendedUse,
    baseline: QualitySignalBaseline | None,
    recent_observations: list[QualitySignalObservation],
    active_incidents_count: int,
    governance_compliance_score: float
) -> TrustAssessmentResponse:
```

### Input Example

```python
asset_id = "analytics.sales_summary"
intended_use = IntendedUse.executive_financial_reporting
baseline = QualitySignalBaseline(
    asset_id="analytics.sales_summary",
    expected_refresh_interval_minutes=60,
    expected_null_rate_max=0.02
)
recent_observations = [
    QualitySignalObservation(
        asset_id="analytics.sales_summary",
        observed_at=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc),
        freshness_lag_minutes=360,  # 6 hours stale
        null_rate=0.01
    )
]
active_incidents_count = 1
governance_compliance_score = 0.95
```

### Expected Output

```python
TrustAssessmentResponse(
    asset_id="analytics.sales_summary",
    display_name="Sales Summary",
    intended_use=IntendedUse.executive_financial_reporting,
    trust_score=0.42,
    dimensions=TrustDimensionScore(
        freshness=0.30,  # Degraded due to 6h staleness
        quality=0.85,    # Good (low null rate)
        lineage_provenance=0.75,  # Moderate
        governance_status=0.95   # Excellent
    ),
    active_incidents_count=1,
    explanation="Trust score significantly degraded due to active upstream staleness incident (warehouse.orders, 6h stale). Freshness dimension weighted heavily for executive financial reporting use case. Quality and governance remain strong.",
    trust_score_before_incidents=0.78  # Hypothetical if incident resolved
)
```

### Implementation Strategy

1. **Calculate dimension scores:**
   
   - **Freshness:**
     ```python
     if baseline and recent_observations:
         lag = recent_observations[-1].freshness_lag_minutes
         expected = baseline.expected_refresh_interval_minutes
         freshness_score = max(0.0, 1.0 - (lag / (expected * 2)))
     else:
         freshness_score = 0.5  # Unknown
     ```
   
   - **Quality:**
     ```python
     if baseline and recent_observations:
         null_rate = recent_observations[-1].null_rate or 0.0
         expected_max = baseline.expected_null_rate_max or 0.1
         quality_score = max(0.0, 1.0 - (null_rate / expected_max))
     else:
         quality_score = 0.5
     ```
   
   - **Lineage/Provenance** (implemented in `ML/subrav_engine.py`):
     ```python
     lineage_provenance_score = (
         0.85
         if active_incidents_count <= 0
         else max(0.45, min(0.85, 0.85 - 0.10 * active_incidents_count))
     )
     ```
   
   - **Governance Status:**
     ```python
     governance_status_score = governance_compliance_score
     ```

2. **Weight dimensions by `intended_use` (exact `PURPOSE_WEIGHTS` & `INCIDENT_MULTIPLIERS` in `ML/subrav_engine.py`):**
   
   ```python
   PURPOSE_WEIGHTS = {
       IntendedUse.executive_financial_reporting: {
           "freshness": 0.35,
           "quality": 0.20,
           "lineage_provenance": 0.15,
           "governance_status": 0.30,
       },
       IntendedUse.ml_model_training: {
           "freshness": 0.20,
           "quality": 0.40,
           "lineage_provenance": 0.25,
           "governance_status": 0.15,
       },
       IntendedUse.internal_exploratory_analysis: {
           "freshness": 0.20,
           "quality": 0.30,
           "lineage_provenance": 0.30,
           "governance_status": 0.20,
       },
   }

   INCIDENT_MULTIPLIERS = {
       IntendedUse.executive_financial_reporting: 0.48,
       IntendedUse.ml_model_training: 0.65,
       IntendedUse.internal_exploratory_analysis: 0.97,
   }
   ```

3. **Calculate weighted trust score:**
   ```python
   trust_score = (
       dimensions.freshness * weights["freshness"] +
       dimensions.quality * weights["quality"] +
       dimensions.lineage_provenance * weights["lineage_provenance"] +
       dimensions.governance_status * weights["governance_status"]
   )
   ```

4. **If `active_incidents_count > 0`:**
   - Calculate `trust_score_before_incidents` (hypothetical with freshness=0.9, etc.)
   - Explain impact in `explanation` field

5. **Generate explanation** (human-readable, 2-3 sentences)

---

## Running Unit Tests

Unit tests live in [`ML/tests/test_ml_engine.py`](../../ML/tests/test_ml_engine.py) (`6` tests covering all 4 functions and edge cases):

```powershell
# From repo root (after installing ML/requirements.txt)
.\backend\.venv\Scripts\python.exe -m pytest ML/tests -v
```

---

## Handoff Checklist

- [x] `detect_anomalies` implemented (baseline thresholds, MAD z-score, schema rename check, zero-null policy, `IsolationForest`)
- [x] `rank_root_causes` implemented (DAG BFS, causal-origin scoring, pipeline failures, Pearson correlation, confidence `<= 0.95`, mandatory `uncertainty_note`)
- [x] `propagate_downstream_impact` implemented (`direct`/`indirect_downstream`, dashboard/report `critical` escalation)
- [x] `evaluate_trust_for_purpose` implemented (exponential freshness decay, purpose weights, incident multipliers, dynamic `lineage_provenance`)
- [x] All functions return valid Pydantic v2 models
- [x] Unit tests created in `ML/tests/test_ml_engine.py` (6 tests)
- [x] Zero imports of FastAPI, SQLAlchemy, or database code

---

**Questions?** Contact Om for clarifications on function signatures or expected behavior.
