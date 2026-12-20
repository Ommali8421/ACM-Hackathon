"""ML/Analytics interface for Subrav's pure-Python implementations.

This module defines clean function signatures that Subrav will implement.
All functions use Pydantic models from app.schemas for type safety.

IMPLEMENTATION NOTES FOR SUBRAV:
- Use pure Python + standard libraries (numpy, pandas, scikit-learn)
- Do NOT import FastAPI, SQLAlchemy, or any database code
- Return Pydantic models defined in app.schemas
- Implement statistical/ML logic for anomaly detection, RCA ranking, impact propagation, trust scoring
- See backend/docs/ML_CONTRACT_FOR_SUBRAV.md for detailed specifications and sample I/O
"""
from pathlib import Path
import sys

from app.schemas.observability import QualitySignalBaseline, QualitySignalObservation, AnomalyResult
from app.schemas.incident import IncidentType, RootCauseCandidate, ImpactedAsset
from app.schemas.lineage import LineageGraphResponse
from app.schemas.trust import IntendedUse, TrustAssessmentResponse

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ML import subrav_engine as _impl  # noqa: E402


def detect_anomalies(
    asset_id: str,
    baseline: QualitySignalBaseline,
    recent_observations: list[QualitySignalObservation]
) -> list[AnomalyResult]:
    """
    Detect anomalies by comparing recent observations against baseline.
    
    Args:
        asset_id: Asset identifier
        baseline: Expected quality signal metrics
        recent_observations: Recent observations to analyze
    
    Returns:
        List of detected anomalies (freshness, volume, schema, quality)
    
    Implementation Strategy:
        - Compare freshness_lag_minutes vs expected_refresh_interval_minutes
        - Compare row_count vs expected_row_count_min/max
        - Detect schema_drift (column count/names mismatch)
        - Compare null_rate vs expected_null_rate_max
        - Return AnomalyResult for each detected issue with severity (info, warning, critical)
    """
    return _impl.detect_anomalies(asset_id, baseline, recent_observations)


def rank_root_causes(
    incident_id: str,
    incident_type: IncidentType,
    target_asset_id: str,
    lineage_graph: LineageGraphResponse,
    baselines: dict[str, QualitySignalBaseline],
    recent_observations: dict[str, list[QualitySignalObservation]]
) -> list[RootCauseCandidate]:
    """
    Rank potential root causes for an incident with evidence and uncertainty.
    
    Args:
        incident_id: Unique incident identifier
        incident_type: Type of incident (upstream_staleness, volume_drop, schema_drift)
        target_asset_id: Asset where incident manifested
        lineage_graph: Complete lineage graph with upstream/downstream nodes and edges
        baselines: Baselines for all assets (keyed by asset_id)
        recent_observations: Recent observations for all assets (keyed by asset_id)
    
    Returns:
        Ranked list of RootCauseCandidate with evidence, plausibility_rank, confidence_score, uncertainty_note
    
    Implementation Strategy:
        - Traverse lineage_graph upstream from target_asset_id
        - For each upstream asset, check for anomalies (call detect_anomalies)
        - Rank by: proximity to target, severity of anomalies, pipeline failure status
        - Generate explicit evidence items (e.g., "Last refresh: 6 hours ago", "ETL job failed at 03:14 UTC")
        - Add mandatory uncertainty_note: "This is a plausible evidence-supported explanation, not definitive proof."
    
    CRITICAL: Every RootCauseCandidate MUST include:
        - evidence: list[str] with 2+ explicit evidence items
        - uncertainty_note: str stating this is plausible, not definitive
    """
    return _impl.rank_root_causes(
        incident_id,
        incident_type,
        target_asset_id,
        lineage_graph,
        baselines,
        recent_observations,
    )


def propagate_downstream_impact(
    target_asset_id: str,
    incident_type: IncidentType,
    lineage_graph: LineageGraphResponse
) -> list[ImpactedAsset]:
    """
    Propagate downstream impact of an incident through the lineage graph.
    
    Args:
        target_asset_id: Asset where incident originated
        incident_type: Type of incident
        lineage_graph: Complete lineage graph
    
    Returns:
        List of ImpactedAsset (direct + indirect downstream) with severity and explanation
    
    Implementation Strategy:
        - Start from target_asset_id
        - Traverse lineage_graph downstream (follow to_asset_id edges)
        - Direct impact: immediate downstream assets (severity: high or critical)
        - Indirect impact: further downstream (severity degrades with distance)
        - Generate explanation for each impacted asset
    """
    return _impl.propagate_downstream_impact(target_asset_id, incident_type, lineage_graph)


def evaluate_trust_for_purpose(
    asset_id: str,
    intended_use: IntendedUse,
    baseline: QualitySignalBaseline | None,
    recent_observations: list[QualitySignalObservation],
    active_incidents_count: int,
    governance_compliance_score: float
) -> TrustAssessmentResponse:
    """
    Evaluate purpose-aware trust score for an asset.
    
    Args:
        asset_id: Asset identifier
        intended_use: Intended use case (executive_financial_reporting, ml_model_training, internal_exploratory_analysis)
        baseline: Expected quality baseline (None if not set)
        recent_observations: Recent quality observations
        active_incidents_count: Number of active incidents affecting this asset
        governance_compliance_score: Governance compliance score (0.0 to 1.0)
    
    Returns:
        TrustAssessmentResponse with overall trust_score, dimension breakdown, and explanation
    
    Implementation Strategy:
        - Calculate dimension scores:
            * freshness: based on recent_observations freshness_lag vs baseline
            * quality: based on null_rate, schema_drift
            * lineage_provenance: (placeholder, can enhance with upstream trust propagation)
            * governance_status: use governance_compliance_score
        
        - Weight dimensions by intended_use:
            * executive_financial_reporting: high weight on governance + freshness
            * ml_model_training: high weight on quality + freshness
            * internal_exploratory_analysis: more tolerant, balanced weights
        
        - Calculate overall trust_score as weighted average
        
        - If active_incidents_count > 0:
            * Degrade trust_score
            * Calculate trust_score_before_incidents (hypothetical if incidents resolved)
            * Explain impact in explanation field
        
        - Generate human-readable explanation
    
    CRITICAL: Response MUST include:
        - dimensions: TrustDimensionScore with all 4 dimension scores
        - explanation: str explaining score and incident impact
    """
    return _impl.evaluate_trust_for_purpose(
        asset_id,
        intended_use,
        baseline,
        recent_observations,
        active_incidents_count,
        governance_compliance_score,
    )
