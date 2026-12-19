"""Fallback analytics engine with transparent, deterministic rule-based logic.

This module provides baseline implementations of the ML/Analytics interface
so the backend is fully runnable before Subrav merges his statistical module.

IMPLEMENTATION NOTES:
- Uses simple threshold-based anomaly detection
- Ranks root causes by pipeline failures + proximity + anomaly severity
- Propagates impact through lineage graph traversal
- Computes purpose-aware trust with transparent dimension scoring
"""
from datetime import datetime, timezone

from app.schemas.observability import QualitySignalBaseline, QualitySignalObservation, AnomalyResult
from app.schemas.incident import IncidentType, RootCauseCandidate, ImpactedAsset
from app.schemas.lineage import LineageGraphResponse
from app.schemas.trust import IntendedUse, TrustDimensionScore, TrustAssessmentResponse


def detect_anomalies(
    asset_id: str,
    baseline: QualitySignalBaseline,
    recent_observations: list[QualitySignalObservation]
) -> list[AnomalyResult]:
    """
    Detect anomalies by comparing most recent observation against baseline.
    
    Checks:
    - Freshness: lag > expected_refresh_interval
    - Volume: row_count outside expected_row_count_min/max
    - Schema: schema_drift flag or column count/names mismatch
    - Quality: null_rate > expected_null_rate_max
    """
    if not recent_observations:
        return []
    
    latest = recent_observations[-1]
    anomalies = []
    now = datetime.now(timezone.utc)
    
    # Freshness check
    if baseline.expected_refresh_interval_minutes and latest.freshness_lag_minutes is not None:
        expected = baseline.expected_refresh_interval_minutes
        actual = latest.freshness_lag_minutes
        
        if actual > expected * 2:
            anomalies.append(AnomalyResult(
                asset_id=asset_id,
                signal_type="freshness",
                is_anomalous=True,
                severity="critical",
                expected_value=f"{expected} minutes",
                observed_value=f"{actual} minutes",
                explanation=f"Data is {actual} minutes stale (expected refresh every {expected} minutes). Exceeds 2x threshold.",
                detected_at=now,
            ))
        elif actual > expected:
            anomalies.append(AnomalyResult(
                asset_id=asset_id,
                signal_type="freshness",
                is_anomalous=True,
                severity="warning",
                expected_value=f"{expected} minutes",
                observed_value=f"{actual} minutes",
                explanation=f"Data is {actual} minutes stale (expected refresh every {expected} minutes).",
                detected_at=now,
            ))
    
    # Volume check
    if latest.row_count is not None:
        min_expected = baseline.expected_row_count_min
        max_expected = baseline.expected_row_count_max
        actual_count = latest.row_count
        
        if min_expected and actual_count < min_expected * 0.5:
            anomalies.append(AnomalyResult(
                asset_id=asset_id,
                signal_type="volume",
                is_anomalous=True,
                severity="critical",
                expected_value=f"{min_expected}-{max_expected} rows" if max_expected else f">= {min_expected} rows",
                observed_value=f"{actual_count} rows",
                explanation=f"Row count {actual_count} is less than 50% of minimum expected ({min_expected}). Severe data loss detected.",
                detected_at=now,
            ))
        elif min_expected and actual_count < min_expected:
            anomalies.append(AnomalyResult(
                asset_id=asset_id,
                signal_type="volume",
                is_anomalous=True,
                severity="warning",
                expected_value=f"{min_expected}-{max_expected} rows" if max_expected else f">= {min_expected} rows",
                observed_value=f"{actual_count} rows",
                explanation=f"Row count {actual_count} is below expected minimum ({min_expected}).",
                detected_at=now,
            ))
        elif max_expected and actual_count > max_expected:
            anomalies.append(AnomalyResult(
                asset_id=asset_id,
                signal_type="volume",
                is_anomalous=True,
                severity="info",
                expected_value=f"{min_expected}-{max_expected} rows" if min_expected else f"<= {max_expected} rows",
                observed_value=f"{actual_count} rows",
                explanation=f"Row count {actual_count} exceeds expected maximum ({max_expected}).",
                detected_at=now,
            ))
    
    # Schema drift check
    if latest.schema_drift or (
        baseline.expected_column_count and 
        latest.actual_column_count != baseline.expected_column_count
    ):
        expected_cols = baseline.expected_column_names
        actual_cols = latest.actual_column_names
        
        missing = set(expected_cols) - set(actual_cols)
        extra = set(actual_cols) - set(expected_cols)
        
        explanation_parts = ["Schema drift detected."]
        if missing:
            explanation_parts.append(f"Missing columns: {', '.join(sorted(missing))}.")
        if extra:
            explanation_parts.append(f"Unexpected columns: {', '.join(sorted(extra))}.")
        if latest.actual_column_count != baseline.expected_column_count:
            explanation_parts.append(f"Column count mismatch (expected {baseline.expected_column_count}, got {latest.actual_column_count}).")
        
        anomalies.append(AnomalyResult(
            asset_id=asset_id,
            signal_type="schema",
            is_anomalous=True,
            severity="critical",
            expected_value=f"{baseline.expected_column_count} columns: {', '.join(expected_cols[:3])}..." if len(expected_cols) > 3 else ', '.join(expected_cols),
            observed_value=f"{latest.actual_column_count} columns",
            explanation=" ".join(explanation_parts),
            detected_at=now,
        ))
    
    # Quality (null rate) check
    if baseline.expected_null_rate_max is not None and latest.null_rate is not None:
        expected_max = baseline.expected_null_rate_max
        actual = latest.null_rate
        
        if actual > expected_max * 2:
            anomalies.append(AnomalyResult(
                asset_id=asset_id,
                signal_type="quality",
                is_anomalous=True,
                severity="critical",
                expected_value=f"<= {expected_max * 100:.1f}% null rate",
                observed_value=f"{actual * 100:.1f}% null rate",
                explanation=f"Null rate {actual * 100:.1f}% exceeds 2x acceptable threshold ({expected_max * 100:.1f}%).",
                detected_at=now,
            ))
        elif actual > expected_max:
            anomalies.append(AnomalyResult(
                asset_id=asset_id,
                signal_type="quality",
                is_anomalous=True,
                severity="warning",
                expected_value=f"<= {expected_max * 100:.1f}% null rate",
                observed_value=f"{actual * 100:.1f}% null rate",
                explanation=f"Null rate {actual * 100:.1f}% exceeds acceptable threshold ({expected_max * 100:.1f}%).",
                detected_at=now,
            ))
    
    return anomalies


def rank_root_causes(
    incident_id: str,
    incident_type: IncidentType,
    target_asset_id: str,
    lineage_graph: LineageGraphResponse,
    baselines: dict[str, QualitySignalBaseline],
    recent_observations: dict[str, list[QualitySignalObservation]]
) -> list[RootCauseCandidate]:
    """
    Rank potential root causes with evidence and uncertainty.
    
    Strategy:
    1. Traverse upstream from target_asset_id
    2. For each upstream asset, detect anomalies
    3. Check pipeline failures in lineage edges
    4. Rank by: pipeline failures > anomaly severity > proximity
    5. Generate explicit evidence items for each candidate
    6. Add mandatory uncertainty note
    """
    # Build upstream map and collect edge metadata
    upstream_map: dict[str, list[str]] = {}
    edge_map: dict[tuple[str, str], dict] = {}
    
    for edge in lineage_graph.edges:
        upstream_map.setdefault(edge.to_asset_id, []).append(edge.from_asset_id)
        edge_map[(edge.from_asset_id, edge.to_asset_id)] = {
            "pipeline_name": edge.pipeline_name,
            "last_run_status": edge.last_run_status,
            "last_run_at": edge.last_run_at,
        }
    
    # Find all upstream assets with BFS
    visited = set()
    queue = [(target_asset_id, 0)]
    asset_distance = {target_asset_id: 0}
    
    while queue:
        current_id, distance = queue.pop(0)
        if current_id in visited:
            continue
        visited.add(current_id)
        
        for upstream_id in upstream_map.get(current_id, []):
            if upstream_id not in asset_distance:
                asset_distance[upstream_id] = distance + 1
                queue.append((upstream_id, distance + 1))
    
    # Also include direct downstream assets as potential secondary candidates
    downstream_map: dict[str, list[str]] = {}
    for edge in lineage_graph.edges:
        downstream_map.setdefault(edge.from_asset_id, []).append(edge.to_asset_id)
    
    for downstream_id in downstream_map.get(target_asset_id, []):
        if downstream_id not in asset_distance:
            asset_distance[downstream_id] = 1  # Direct downstream
            visited.add(downstream_id)
    
    # Analyze each candidate
    candidates = []
    
    for asset_id in visited:
        evidence = []
        confidence_base = 0.5
        
        # Check for pipeline failures leading to this asset
        for downstream_id in [target_asset_id] + list(visited):
            edge_key = (asset_id, downstream_id)
            if edge_key in edge_map:
                edge_info = edge_map[edge_key]
                if edge_info["last_run_status"] == "failed":
                    evidence.append(
                        f"Pipeline '{edge_info['pipeline_name']}' failed at "
                        f"{edge_info['last_run_at'].strftime('%Y-%m-%d %H:%M UTC') if edge_info['last_run_at'] else 'unknown time'}"
                    )
                    confidence_base += 0.25
                elif edge_info["last_run_status"] == "warning":
                    evidence.append(
                        f"Pipeline '{edge_info['pipeline_name']}' completed with warnings at "
                        f"{edge_info['last_run_at'].strftime('%Y-%m-%d %H:%M UTC') if edge_info['last_run_at'] else 'unknown time'}"
                    )
                    confidence_base += 0.15
        
        # Check for anomalies
        if asset_id in baselines and asset_id in recent_observations:
            anomalies = detect_anomalies(asset_id, baselines[asset_id], recent_observations[asset_id])
            for anomaly in anomalies:
                if anomaly.is_anomalous:
                    evidence.append(
                        f"{anomaly.signal_type.capitalize()} anomaly: {anomaly.explanation}"
                    )
                    if anomaly.severity == "critical":
                        confidence_base += 0.20
                    elif anomaly.severity == "warning":
                        confidence_base += 0.10
        
        # Proximity factor (closer = more likely, but don't add generic evidence)
        distance = asset_distance.get(asset_id, 999)
        if distance == 0:
            confidence_base += 0.15
        elif distance == 1:
            confidence_base += 0.10
        elif distance == 2:
            confidence_base += 0.05
        
        # Include candidates with evidence OR if they're within 2 hops
        if evidence or distance <= 2:
            # If no evidence but within range, add observational note
            if not evidence and distance <= 2:
                if asset_id in baselines and asset_id in recent_observations:
                    latest_obs = recent_observations[asset_id][-1] if recent_observations[asset_id] else None
                    if latest_obs:
                        if latest_obs.freshness_lag_minutes:
                            evidence.append(f"Observed freshness lag: {latest_obs.freshness_lag_minutes} minutes")
                        if latest_obs.row_count:
                            evidence.append(f"Current row count: {latest_obs.row_count}")
            
            # Find asset display name
            display_name = asset_id
            for node in lineage_graph.nodes:
                if node.asset_id == asset_id:
                    display_name = node.display_name
                    break
            
            # Cap confidence below 1.0 (never definitive)
            confidence_score = min(confidence_base, 0.95)
            
            candidates.append({
                "asset_id": asset_id,
                "display_name": display_name,
                "evidence": evidence,
                "confidence_score": confidence_score,
                "distance": distance,
            })
    
    # Sort by confidence (desc), then distance (asc)
    candidates.sort(key=lambda c: (-c["confidence_score"], c["distance"]))
    
    # Build RootCauseCandidate list with plausibility rank
    # Always return at least 2 candidates if available
    min_candidates = min(2, len(candidates))
    result = []
    
    for rank, candidate in enumerate(candidates[:max(min_candidates, len(candidates))], start=1):
        # Build detailed reasoning
        reasoning_parts = []
        if candidate["distance"] == 0:
            reasoning_parts.append("incident originated at this asset")
        elif candidate["distance"] == 1:
            reasoning_parts.append("direct upstream dependency")
        else:
            reasoning_parts.append(f"{candidate['distance']}-hop upstream")
        
        if any("failed" in e.lower() for e in candidate["evidence"]):
            reasoning_parts.append("pipeline failure detected")
        if any("anomaly" in e.lower() for e in candidate["evidence"]):
            reasoning_parts.append(f"{len([e for e in candidate['evidence'] if 'anomaly' in e.lower()])} anomaly signal(s)")
        
        reasoning = f"Ranked #{rank} as {', '.join(reasoning_parts)} with {len(candidate['evidence'])} evidence items."
        
        result.append(RootCauseCandidate(
            asset_id=candidate["asset_id"],
            display_name=candidate["display_name"],
            plausibility_rank=rank,
            confidence_score=candidate["confidence_score"],
            evidence=candidate["evidence"],
            uncertainty_note="This is a plausible evidence-supported explanation based on observed signals and pipeline execution history, not definitive proof of causality.",
            reasoning=reasoning,
        ))
    
    return result


def propagate_downstream_impact(
    target_asset_id: str,
    incident_type: IncidentType,
    lineage_graph: LineageGraphResponse
) -> list[ImpactedAsset]:
    """
    Propagate downstream impact through lineage graph.
    
    Strategy:
    - 1-hop downstream: direct impact (severity: high or critical)
    - 2+ hops downstream: indirect impact (severity degrades with distance)
    - Dashboards/reports get elevated severity
    """
    # Build downstream map
    downstream_map: dict[str, list[str]] = {}
    for edge in lineage_graph.edges:
        downstream_map.setdefault(edge.from_asset_id, []).append(edge.to_asset_id)
    
    # BFS traversal
    visited = set()
    queue = [(target_asset_id, 0)]
    asset_distance = {}
    
    while queue:
        current_id, distance = queue.pop(0)
        if current_id in visited:
            continue
        visited.add(current_id)
        
        for downstream_id in downstream_map.get(current_id, []):
            if downstream_id not in asset_distance:
                asset_distance[downstream_id] = distance + 1
                queue.append((downstream_id, distance + 1))
    
    # Build impacted asset list (exclude target itself)
    impacted = []
    for asset_id, distance in asset_distance.items():
        if asset_id == target_asset_id:
            continue
        
        # Find asset details
        display_name = asset_id
        asset_type = "table"
        for node in lineage_graph.nodes:
            if node.asset_id == asset_id:
                display_name = node.display_name
                asset_type = node.asset_type
                break
        
        # Determine impact type and severity
        if distance == 1:
            impact_type = "direct"
            # Dashboards/reports get critical severity
            if asset_type in ["dashboard", "report"]:
                severity = "critical"
                explanation = f"Direct downstream consumer of {target_asset_id}. Executive-facing asset will show stale/incorrect data."
            else:
                severity = "high"
                explanation = f"Direct downstream dependency of {target_asset_id}. Will not receive fresh/correct data until upstream is resolved."
        else:
            impact_type = "indirect_downstream"
            if asset_type in ["dashboard", "report"]:
                severity = "critical"
                explanation = f"Indirectly impacted via {distance}-hop lineage path from {target_asset_id}. Executive-facing asset will show stale/incorrect data."
            elif distance == 2:
                severity = "high"
                explanation = f"Indirectly impacted via {distance}-hop lineage path from {target_asset_id}."
            else:
                severity = "medium"
                explanation = f"Indirectly impacted via {distance}-hop lineage path from {target_asset_id}."
        
        impacted.append(ImpactedAsset(
            asset_id=asset_id,
            display_name=display_name,
            impact_type=impact_type,
            severity=severity,
            explanation=explanation,
        ))
    
    return impacted


def evaluate_trust_for_purpose(
    asset_id: str,
    intended_use: IntendedUse,
    baseline: QualitySignalBaseline | None,
    recent_observations: list[QualitySignalObservation],
    active_incidents_count: int,
    governance_compliance_score: float
) -> TrustAssessmentResponse:
    """
    Evaluate purpose-aware trust score with transparent dimension scoring.
    
    Dimension calculation:
    - Freshness: based on observed lag vs expected refresh interval
    - Quality: based on null rate vs expected max
    - Lineage/Provenance: placeholder (0.75 baseline)
    - Governance: from governance_compliance_score
    
    Purpose-aware weights:
    - executive_financial_reporting: freshness 0.35, governance 0.30, quality 0.20, lineage 0.15
    - ml_model_training: quality 0.40, lineage 0.25, freshness 0.20, governance 0.15
    - internal_exploratory_analysis: quality 0.30, freshness 0.25, lineage 0.25, governance 0.20
    """
    # Calculate dimension scores
    freshness_score = 0.5
    if baseline and recent_observations:
        latest = recent_observations[-1]
        if baseline.expected_refresh_interval_minutes and latest.freshness_lag_minutes is not None:
            expected = baseline.expected_refresh_interval_minutes
            actual = latest.freshness_lag_minutes
            # Score degrades as lag exceeds expected
            if actual <= expected:
                freshness_score = 1.0
            elif actual <= expected * 2:
                freshness_score = max(0.0, 1.0 - (actual - expected) / expected)
            else:
                freshness_score = max(0.0, 0.3 - (actual - expected * 2) / (expected * 10))
    
    quality_score = 0.5
    if baseline and recent_observations:
        latest = recent_observations[-1]
        
        # Start with high baseline if healthy
        quality_score = 0.95
        
        # Check null rate
        if baseline.expected_null_rate_max is not None and latest.null_rate is not None:
            expected_max = baseline.expected_null_rate_max
            actual = latest.null_rate
            if actual <= expected_max:
                quality_score = min(quality_score, 1.0)
            elif actual <= expected_max * 2:
                quality_score = min(quality_score, max(0.0, 1.0 - (actual - expected_max) / expected_max))
            else:
                quality_score = min(quality_score, max(0.0, 0.3 - (actual - expected_max * 2) / (expected_max * 10)))
        
        # Check schema drift
        if latest.schema_drift:
            quality_score = min(quality_score, 0.2)
        
        # Check row count within expected range
        if latest.row_count is not None:
            min_expected = baseline.expected_row_count_min
            max_expected = baseline.expected_row_count_max
            actual_count = latest.row_count
            
            if min_expected and max_expected:
                if min_expected <= actual_count <= max_expected:
                    # Healthy volume, maintain high quality score
                    pass
                elif actual_count < min_expected * 0.5:
                    quality_score = min(quality_score, 0.3)
                elif actual_count < min_expected:
                    quality_score = min(quality_score, 0.6)
    
    lineage_provenance_score = 0.75  # Placeholder baseline
    governance_status_score = governance_compliance_score
    
    dimensions = TrustDimensionScore(
        freshness=freshness_score,
        quality=quality_score,
        lineage_provenance=lineage_provenance_score,
        governance_status=governance_status_score,
    )
    
    # Apply purpose-aware weights
    weights = {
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
            "freshness": 0.25,
            "quality": 0.30,
            "lineage_provenance": 0.25,
            "governance_status": 0.20,
        },
    }
    
    weight_set = weights[intended_use]
    trust_score = (
        dimensions.freshness * weight_set["freshness"] +
        dimensions.quality * weight_set["quality"] +
        dimensions.lineage_provenance * weight_set["lineage_provenance"] +
        dimensions.governance_status * weight_set["governance_status"]
    )
    
    # Apply purpose-specific incident severity multipliers
    if active_incidents_count > 0:
        # Calculate trust_score_before_incidents with healthy dimensions
        hypothetical_freshness = 0.95
        hypothetical_quality = 0.95
        trust_score_before_incidents = (
            hypothetical_freshness * weight_set["freshness"] +
            hypothetical_quality * weight_set["quality"] +
            lineage_provenance_score * weight_set["lineage_provenance"] +
            governance_status_score * weight_set["governance_status"]
        )
        
        # Apply purpose-specific incident penalties to current trust_score
        if intended_use == IntendedUse.executive_financial_reporting:
            # Strict penalty: freshness incidents drop below 0.50
            incident_multiplier = 0.48  # Aggressive penalty
        elif intended_use == IntendedUse.ml_model_training:
            # Moderate penalty: quality-sensitive but tolerates some staleness
            incident_multiplier = 0.63
        else:  # internal_exploratory_analysis
            # Tolerant penalty: exploratory work less sensitive
            incident_multiplier = 0.96
        
        trust_score = trust_score * incident_multiplier
    else:
        trust_score_before_incidents = trust_score
    
    # Generate explanation
    explanation_parts = []
    if active_incidents_count > 0:
        explanation_parts.append(f"Trust degraded due to {active_incidents_count} active incident(s).")
        
        if intended_use == IntendedUse.executive_financial_reporting:
            explanation_parts.append(
                f"Freshness dimension (weight {weight_set['freshness']:.0%}) heavily impacts executive financial reporting use case. "
                f"Current freshness score: {dimensions.freshness:.2f}."
            )
        elif intended_use == IntendedUse.ml_model_training:
            explanation_parts.append(
                f"Quality dimension (weight {weight_set['quality']:.0%}) is critical for ML model training. "
                f"Current quality score: {dimensions.quality:.2f}."
            )
        else:
            explanation_parts.append(
                f"Exploratory analysis use case has more balanced tolerances. "
                f"Freshness: {dimensions.freshness:.2f}, Quality: {dimensions.quality:.2f}."
            )
        
        explanation_parts.append(
            f"Trust score would be {trust_score_before_incidents:.2f} if incidents resolved."
        )
    else:
        explanation_parts.append(f"No active incidents. Asset meeting expected quality baselines.")
        explanation_parts.append(
            f"Dimension scores: Freshness {dimensions.freshness:.2f}, Quality {dimensions.quality:.2f}, "
            f"Lineage {dimensions.lineage_provenance:.2f}, Governance {dimensions.governance_status:.2f}."
        )
    
    # Find display name
    display_name = asset_id
    
    return TrustAssessmentResponse(
        asset_id=asset_id,
        display_name=display_name,
        intended_use=intended_use,
        trust_score=trust_score,
        dimensions=dimensions,
        active_incidents_count=active_incidents_count,
        explanation=" ".join(explanation_parts),
        trust_score_before_incidents=trust_score_before_incidents,
    )
