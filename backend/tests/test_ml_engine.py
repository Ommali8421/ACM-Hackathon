"""Unit tests for Subrav's pure-Python ML/analytics engine (app.ml.interface)."""
from datetime import datetime, timedelta, timezone

from app.ml.interface import (
    detect_anomalies,
    evaluate_trust_for_purpose,
    propagate_downstream_impact,
    rank_root_causes,
)
from app.schemas.incident import IncidentType
from app.schemas.lineage import LineageEdge, LineageGraphResponse, LineageNode
from app.schemas.observability import QualitySignalBaseline, QualitySignalObservation
from app.schemas.trust import IntendedUse


def _utc(minutes_ago: int = 0) -> datetime:
    return datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc) - timedelta(minutes=minutes_ago)


def _sample_baseline(asset_id: str = "warehouse.orders") -> QualitySignalBaseline:
    return QualitySignalBaseline(
        asset_id=asset_id,
        expected_refresh_interval_minutes=60,
        expected_row_count_min=10000,
        expected_row_count_max=15000,
        expected_column_count=4,
        expected_column_names=["order_id", "customer_id", "amount", "created_at"],
        expected_null_rate_max=0.05,
        created_at=_utc(10000),
        updated_at=_utc(1000),
    )


def test_detect_anomalies_empty_and_healthy():
    baseline = _sample_baseline()
    assert detect_anomalies("warehouse.orders", baseline, []) == []

    # Unsorted (newest first, as in seed_estate) healthy observations -> no anomalies
    obs = [
        QualitySignalObservation(
            asset_id="warehouse.orders",
            observed_at=_utc(5),
            freshness_lag_minutes=45,
            row_count=12500,
            schema_drift=False,
            actual_column_count=4,
            actual_column_names=["order_id", "customer_id", "amount", "created_at"],
            null_rate=0.01,
        ),
        QualitySignalObservation(
            asset_id="warehouse.orders",
            observed_at=_utc(65),
            freshness_lag_minutes=90,  # Older observation was stale, latest is healthy!
            row_count=12100,
            schema_drift=False,
            actual_column_count=4,
            actual_column_names=["order_id", "customer_id", "amount", "created_at"],
            null_rate=0.02,
        ),
    ]
    assert detect_anomalies("warehouse.orders", baseline, obs) == []


def test_detect_anomalies_freshness_volume_quality_and_isolation_forest():
    baseline = _sample_baseline()
    # 6 historical healthy observations + 1 anomalous latest observation
    observations = [
        QualitySignalObservation(
            asset_id="warehouse.orders",
            observed_at=_utc(60 * (7 - i)),
            freshness_lag_minutes=45 + (i % 3) * 5,
            row_count=12000 + i * 100,
            schema_drift=False,
            actual_column_count=4,
            actual_column_names=["order_id", "customer_id", "amount", "created_at"],
            null_rate=0.01,
        )
        for i in range(6)
    ]
    observations.append(
        QualitySignalObservation(
            asset_id="warehouse.orders",
            observed_at=_utc(0),
            freshness_lag_minutes=360,  # 6x expected -> critical
            row_count=4000,  # < 50% of 10000 -> critical
            schema_drift=False,
            actual_column_count=4,
            actual_column_names=["order_id", "customer_id", "amount", "created_at"],
            null_rate=0.12,  # > 2x 0.05 -> critical
        )
    )

    anomalies = detect_anomalies("warehouse.orders", baseline, observations)
    by_type = {a.signal_type: a for a in anomalies}

    assert set(by_type.keys()) == {"freshness", "volume", "quality"}
    assert by_type["freshness"].severity == "critical"
    assert by_type["volume"].severity == "critical"
    assert by_type["quality"].severity == "critical"
    assert "z-score" in by_type["freshness"].explanation.lower()
    assert "isolationforest" in by_type["freshness"].explanation.lower()


def test_detect_anomalies_schema_rename_and_zero_null_policy():
    baseline = QualitySignalBaseline(
        asset_id="fact_daily_revenue",
        expected_refresh_interval_minutes=60,
        expected_row_count_min=300,
        expected_row_count_max=1000,
        expected_column_count=3,
        expected_column_names=["revenue_date", "total_orders", "total_revenue_usd"],
        expected_null_rate_max=0.0,
        created_at=_utc(1000),
        updated_at=_utc(100),
    )
    obs = [
        QualitySignalObservation(
            asset_id="fact_daily_revenue",
            observed_at=_utc(0),
            freshness_lag_minutes=30,
            row_count=500,
            schema_drift=False,  # Even if flag is False, column rename should be caught
            actual_column_count=3,
            actual_column_names=["revenue_date", "total_orders", "total_revenue_cents"],
            null_rate=0.15,
        )
    ]

    anomalies = detect_anomalies("fact_daily_revenue", baseline, obs)
    by_type = {a.signal_type: a for a in anomalies}
    assert "schema" in by_type
    assert by_type["schema"].severity == "critical"
    assert "total_revenue_usd" in by_type["schema"].explanation
    assert "quality" in by_type
    assert by_type["quality"].severity == "critical"


def test_rank_root_causes_traces_upstream_origin_from_downstream_report():
    lineage = LineageGraphResponse(
        root_asset_id="analytics.sales_summary",
        nodes=[
            LineageNode(asset_id="warehouse.orders", display_name="Orders Table", asset_type="table"),
            LineageNode(asset_id="staging.orders_cleaned", display_name="Cleaned Orders", asset_type="table"),
            LineageNode(asset_id="analytics.sales_summary", display_name="Sales Summary", asset_type="dashboard"),
        ],
        edges=[
            LineageEdge(
                from_asset_id="warehouse.orders",
                to_asset_id="staging.orders_cleaned",
                pipeline_name="daily_orders_clean",
                last_run_status="failed",
                last_run_at=_utc(180),
            ),
            LineageEdge(
                from_asset_id="staging.orders_cleaned",
                to_asset_id="analytics.sales_summary",
                pipeline_name="sales_summary_refresh",
                last_run_status="success",
                last_run_at=_utc(60),
            ),
        ],
        depth_upstream=2,
        depth_downstream=0,
    )

    baselines = {
        "warehouse.orders": _sample_baseline("warehouse.orders"),
        "staging.orders_cleaned": _sample_baseline("staging.orders_cleaned"),
        "analytics.sales_summary": _sample_baseline("analytics.sales_summary"),
    }
    observations = {
        "warehouse.orders": [
            QualitySignalObservation(
                asset_id="warehouse.orders",
                observed_at=_utc(0),
                freshness_lag_minutes=360,
                row_count=12000,
                null_rate=0.01,
            )
        ],
        "staging.orders_cleaned": [
            QualitySignalObservation(
                asset_id="staging.orders_cleaned",
                observed_at=_utc(0),
                freshness_lag_minutes=300,
                row_count=12000,
                null_rate=0.01,
            )
        ],
        "analytics.sales_summary": [
            QualitySignalObservation(
                asset_id="analytics.sales_summary",
                observed_at=_utc(0),
                freshness_lag_minutes=240,
                row_count=12000,
                null_rate=0.01,
            )
        ],
    }

    candidates = rank_root_causes(
        incident_id="inc_001",
        incident_type=IncidentType.upstream_staleness,
        target_asset_id="analytics.sales_summary",
        lineage_graph=lineage,
        baselines=baselines,
        recent_observations=observations,
    )

    assert len(candidates) >= 2
    assert candidates[0].asset_id == "warehouse.orders"
    assert candidates[0].plausibility_rank == 1
    assert 0.0 < candidates[0].confidence_score <= 0.95
    assert any("daily_orders_clean" in ev for ev in candidates[0].evidence)
    for cand in candidates:
        assert len(cand.evidence) >= 1
        assert "plausible" in cand.uncertainty_note.lower()
        assert "not definitive" in cand.uncertainty_note.lower()
        assert cand.confidence_score <= 0.95


def test_propagate_downstream_impact_multihop_and_dashboard_escalation():
    lineage = LineageGraphResponse(
        root_asset_id="warehouse.orders",
        nodes=[
            LineageNode(asset_id="warehouse.orders", display_name="Orders", asset_type="table"),
            LineageNode(asset_id="staging.orders", display_name="Staged Orders", asset_type="table"),
            LineageNode(asset_id="mart.revenue", display_name="Revenue Mart", asset_type="table"),
            LineageNode(asset_id="bi.exec_dash", display_name="Exec Dashboard", asset_type="dashboard"),
            LineageNode(asset_id="ml.archive_export", display_name="Archive Export", asset_type="file"),
        ],
        edges=[
            LineageEdge(from_asset_id="warehouse.orders", to_asset_id="staging.orders"),
            LineageEdge(from_asset_id="staging.orders", to_asset_id="mart.revenue"),
            LineageEdge(from_asset_id="mart.revenue", to_asset_id="bi.exec_dash"),
            LineageEdge(from_asset_id="mart.revenue", to_asset_id="ml.archive_export"),
        ],
        depth_upstream=0,
        depth_downstream=3,
    )

    impacted = propagate_downstream_impact(
        target_asset_id="warehouse.orders",
        incident_type=IncidentType.upstream_staleness,
        lineage_graph=lineage,
    )
    by_id = {item.asset_id: item for item in impacted}

    assert "warehouse.orders" not in by_id
    assert by_id["staging.orders"].impact_type == "direct"
    assert by_id["staging.orders"].severity == "high"
    assert by_id["mart.revenue"].impact_type == "indirect_downstream"
    assert by_id["mart.revenue"].severity == "high"
    assert by_id["bi.exec_dash"].impact_type == "indirect_downstream"
    assert by_id["bi.exec_dash"].severity == "critical"
    assert by_id["ml.archive_export"].severity == "medium"


def test_evaluate_trust_for_purpose_differentiation_and_fallback():
    baseline = _sample_baseline("exec_finance_dashboard")
    stale_obs = [
        QualitySignalObservation(
            asset_id="exec_finance_dashboard",
            observed_at=_utc(0),
            freshness_lag_minutes=180,  # 3x expected 60
            row_count=12000,
            schema_drift=False,
            null_rate=0.01,
        )
    ]

    exec_trust = evaluate_trust_for_purpose(
        asset_id="exec_finance_dashboard",
        intended_use=IntendedUse.executive_financial_reporting,
        baseline=baseline,
        recent_observations=stale_obs,
        active_incidents_count=1,
        governance_compliance_score=0.80,
    )
    ml_trust = evaluate_trust_for_purpose(
        asset_id="exec_finance_dashboard",
        intended_use=IntendedUse.ml_model_training,
        baseline=baseline,
        recent_observations=stale_obs,
        active_incidents_count=1,
        governance_compliance_score=0.80,
    )
    exp_trust = evaluate_trust_for_purpose(
        asset_id="exec_finance_dashboard",
        intended_use=IntendedUse.internal_exploratory_analysis,
        baseline=baseline,
        recent_observations=stale_obs,
        active_incidents_count=1,
        governance_compliance_score=0.80,
    )

    assert exec_trust.trust_score < 0.50
    assert exp_trust.trust_score >= 0.65
    assert exec_trust.trust_score < ml_trust.trust_score < exp_trust.trust_score
    assert exec_trust.trust_score_before_incidents > exec_trust.trust_score
    assert exec_trust.dimensions.governance_status == 0.80

    # Missing baseline / observations should still return valid TrustAssessmentResponse
    unknown_trust = evaluate_trust_for_purpose(
        asset_id="unknown.asset",
        intended_use=IntendedUse.internal_exploratory_analysis,
        baseline=None,
        recent_observations=[],
        active_incidents_count=0,
        governance_compliance_score=1.0,
    )
    assert 0.0 <= unknown_trust.trust_score <= 1.0
    assert unknown_trust.dimensions.freshness == 0.5
    assert unknown_trust.dimensions.quality == 0.5
