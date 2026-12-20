"""Subrav's statistical and ML-backed analytics engine.

Implements pure-Python + numpy/pandas/scikit-learn analytics for:
1. Statistical & multivariate anomaly detection (`detect_anomalies`)
2. Causal-graph & evidence-based root-cause ranking (`rank_root_causes`)
3. Lineage downstream impact propagation (`propagate_downstream_impact`)
4. Purpose-aware explainable trust assessment (`evaluate_trust_for_purpose`)

Strict boundary compliance:
- No FastAPI, SQLAlchemy, or repository imports.
- All outputs use Pydantic v2 models from `app.schemas`.
- Every RCA candidate provides explicit evidence and an uncertainty_note.
"""
from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
import math
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from app.schemas.incident import IncidentType, ImpactedAsset, RootCauseCandidate
from app.schemas.lineage import LineageEdge, LineageGraphResponse, LineageNode
from app.schemas.observability import (
    AnomalyResult,
    QualitySignalBaseline,
    QualitySignalObservation,
)
from app.schemas.trust import (
    IntendedUse,
    TrustAssessmentResponse,
    TrustDimensionScore,
)


UNCERTAINTY_NOTE = (
    "This is a plausible evidence-supported explanation based on observed signals, "
    "pipeline execution history, and lineage topology, not definitive proof of causality."
)

PURPOSE_WEIGHTS: dict[IntendedUse, dict[str, float]] = {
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

INCIDENT_MULTIPLIERS: dict[IntendedUse, float] = {
    IntendedUse.executive_financial_reporting: 0.48,
    IntendedUse.ml_model_training: 0.65,
    IntendedUse.internal_exploratory_analysis: 0.97,
}

_INCIDENT_ALIGNED_SIGNAL: dict[IncidentType, str] = {
    IncidentType.upstream_staleness: "freshness",
    IncidentType.volume_drop: "volume",
    IncidentType.schema_drift: "schema",
}

_SEVERITY_ORDER: dict[str, int] = {
    "critical": 3,
    "high": 3,
    "warning": 2,
    "medium": 2,
    "info": 1,
    "low": 1,
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _sort_observations(
    observations: list[QualitySignalObservation],
) -> list[QualitySignalObservation]:
    """Return observations ordered chronologically ascending by observed_at."""
    return sorted(observations, key=lambda obs: obs.observed_at)


def _compute_robust_zscore(history_values: Iterable[float], current_value: float) -> float | None:
    """Compute modified z-score using MAD (falls back to std when MAD is zero)."""
    vals = np.asarray([float(v) for v in history_values if v is not None], dtype=float)
    if vals.size < 3:
        return None

    median = float(np.median(vals))
    mad = float(np.median(np.abs(vals - median)))
    if mad > 1e-9:
        return 0.6745 * (float(current_value) - median) / mad

    std = float(np.std(vals, ddof=1))
    if std > 1e-9:
        return (float(current_value) - float(np.mean(vals))) / std
    return None


def _isolation_forest_outlier_score(
    sorted_obs: list[QualitySignalObservation],
) -> tuple[bool, float] | None:
    """Run multivariate IsolationForest check when >= 6 observations are available."""
    if len(sorted_obs) < 6:
        return None

    records = [
        {
            "freshness_lag_minutes": obs.freshness_lag_minutes,
            "row_count": obs.row_count,
            "null_rate": obs.null_rate,
        }
        for obs in sorted_obs
    ]
    df = pd.DataFrame(records).dropna(axis=1, how="all")
    if df.empty or df.shape[1] == 0:
        return None

    # Only use columns with non-zero variance
    df = df.fillna(df.median(numeric_only=True))
    non_const_cols = [col for col in df.columns if float(df[col].std(ddof=0)) > 1e-9]
    if not non_const_cols:
        return None

    matrix = StandardScaler().fit_transform(df[non_const_cols].to_numpy(dtype=float))
    model = IsolationForest(
        n_estimators=50,
        contamination=0.15,
        random_state=42,
    )
    preds = model.fit_predict(matrix)
    scores = model.decision_function(matrix)
    return bool(preds[-1] == -1), round(float(scores[-1]), 3)


def _check_freshness(
    asset_id: str,
    baseline: QualitySignalBaseline,
    latest: QualitySignalObservation,
    history: list[QualitySignalObservation],
    now: datetime,
) -> AnomalyResult | None:
    actual = latest.freshness_lag_minutes
    if actual is None:
        return None

    hist_vals = [float(o.freshness_lag_minutes) for o in history if o.freshness_lag_minutes is not None]
    expected = baseline.expected_refresh_interval_minutes
    z_score = _compute_robust_zscore(hist_vals, float(actual))

    if expected:
        if actual <= expected:
            return None
        ratio = actual / expected
        severity = "critical" if (actual > expected * 2 or (z_score is not None and z_score >= 3.0)) else "warning"
        stat_note = f"; robust z-score={z_score:.2f}" if z_score is not None else ""
        explanation = (
            f"Data is {actual} minutes stale (expected refresh every {expected} minutes; "
            f"{ratio:.1f}x baseline{stat_note})."
        )
        expected_str = f"{expected} minutes"
    elif len(hist_vals) >= 5 and z_score is not None and z_score >= 2.5:
        median_lag = float(np.median(hist_vals))
        severity = "critical" if z_score >= 3.5 else "warning"
        explanation = (
            f"Data is {actual} minutes stale compared to empirical historical median "
            f"{median_lag:.0f} minutes (robust z-score={z_score:.2f})."
        )
        expected_str = f"~{median_lag:.0f} minutes (empirical)"
    else:
        return None

    return AnomalyResult(
        asset_id=asset_id,
        signal_type="freshness",
        is_anomalous=True,
        severity=severity,
        expected_value=expected_str,
        observed_value=f"{actual} minutes",
        explanation=explanation,
        detected_at=now,
    )


def _check_volume(
    asset_id: str,
    baseline: QualitySignalBaseline,
    latest: QualitySignalObservation,
    history: list[QualitySignalObservation],
    now: datetime,
) -> AnomalyResult | None:
    actual = latest.row_count
    if actual is None:
        return None

    hist_vals = [float(o.row_count) for o in history if o.row_count is not None]
    min_exp = baseline.expected_row_count_min
    max_exp = baseline.expected_row_count_max
    z_score = _compute_robust_zscore(hist_vals, float(actual))

    if min_exp is not None and max_exp is not None:
        expected_label = f"{min_exp}-{max_exp} rows"
    elif min_exp is not None:
        expected_label = f">= {min_exp} rows"
    elif max_exp is not None:
        expected_label = f"<= {max_exp} rows"
    else:
        expected_label = "empirical historical range"

    stat_note = f" (z-score={z_score:.2f})" if z_score is not None else ""

    if min_exp is not None and actual < min_exp * 0.5:
        drop_pct = ((min_exp - actual) / min_exp) * 100.0 if min_exp > 0 else 0.0
        return AnomalyResult(
            asset_id=asset_id,
            signal_type="volume",
            is_anomalous=True,
            severity="critical",
            expected_value=expected_label,
            observed_value=f"{actual} rows",
            explanation=(
                f"Row count {actual} is {drop_pct:.1f}% below expected minimum ({min_exp}), "
                f"indicating severe data loss{stat_note}."
            ),
            detected_at=now,
        )

    if min_exp is not None and actual < min_exp:
        drop_pct = ((min_exp - actual) / min_exp) * 100.0 if min_exp > 0 else 0.0
        return AnomalyResult(
            asset_id=asset_id,
            signal_type="volume",
            is_anomalous=True,
            severity="warning",
            expected_value=expected_label,
            observed_value=f"{actual} rows",
            explanation=(
                f"Row count {actual} is {drop_pct:.1f}% below expected minimum ({min_exp}){stat_note}."
            ),
            detected_at=now,
        )

    if max_exp is not None and actual > max_exp:
        severity = "warning" if actual > max_exp * 1.5 else "info"
        return AnomalyResult(
            asset_id=asset_id,
            signal_type="volume",
            is_anomalous=True,
            severity=severity,
            expected_value=expected_label,
            observed_value=f"{actual} rows",
            explanation=(
                f"Row count {actual} exceeds expected maximum ({max_exp}){stat_note}."
            ),
            detected_at=now,
        )

    # Empirical IQR / z-score fallback when static min/max bounds are omitted
    if min_exp is None and max_exp is None and len(hist_vals) >= 5 and z_score is not None and abs(z_score) >= 3.0:
        median_rows = float(np.median(hist_vals))
        severity = "critical" if (actual < median_rows * 0.5 or abs(z_score) >= 4.0) else "warning"
        return AnomalyResult(
            asset_id=asset_id,
            signal_type="volume",
            is_anomalous=True,
            severity=severity,
            expected_value=f"~{median_rows:.0f} rows (empirical)",
            observed_value=f"{actual} rows",
            explanation=(
                f"Row count {actual} deviates significantly from empirical median "
                f"{median_rows:.0f} rows{stat_note}."
            ),
            detected_at=now,
        )

    return None


def _check_schema(
    asset_id: str,
    baseline: QualitySignalBaseline,
    latest: QualitySignalObservation,
    now: datetime,
) -> AnomalyResult | None:
    expected_cols = baseline.expected_column_names or []
    actual_cols = latest.actual_column_names or []
    count_mismatch = (
        baseline.expected_column_count is not None
        and latest.actual_column_count is not None
        and latest.actual_column_count != baseline.expected_column_count
    )
    names_mismatch = bool(expected_cols and actual_cols and set(expected_cols) != set(actual_cols))

    if not (latest.schema_drift or count_mismatch or names_mismatch):
        return None

    missing = sorted(set(expected_cols) - set(actual_cols)) if (expected_cols and actual_cols) else []
    extra = sorted(set(actual_cols) - set(expected_cols)) if (expected_cols and actual_cols) else []

    parts = ["Schema drift detected."]
    if missing:
        parts.append(f"Missing columns: {', '.join(missing)}.")
    if extra:
        parts.append(f"Unexpected columns: {', '.join(extra)}.")
    if count_mismatch:
        parts.append(
            f"Column count mismatch (expected {baseline.expected_column_count}, "
            f"got {latest.actual_column_count})."
        )

    if expected_cols:
        preview = ", ".join(expected_cols[:3]) + ("..." if len(expected_cols) > 3 else "")
        expected_str = f"{baseline.expected_column_count or len(expected_cols)} columns ({preview})"
    else:
        expected_str = f"{baseline.expected_column_count} columns"

    return AnomalyResult(
        asset_id=asset_id,
        signal_type="schema",
        is_anomalous=True,
        severity="critical",
        expected_value=expected_str,
        observed_value=f"{latest.actual_column_count if latest.actual_column_count is not None else len(actual_cols)} columns",
        explanation=" ".join(parts),
        detected_at=now,
    )


def _check_quality(
    asset_id: str,
    baseline: QualitySignalBaseline,
    latest: QualitySignalObservation,
    history: list[QualitySignalObservation],
    now: datetime,
) -> AnomalyResult | None:
    expected_max = baseline.expected_null_rate_max
    actual = latest.null_rate
    if expected_max is None or actual is None or actual <= expected_max:
        return None

    z_score = _compute_robust_zscore(
        [o.null_rate for o in history if o.null_rate is not None],
        float(actual),
    )
    stat_note = f" (z-score={z_score:.2f})" if z_score is not None else ""

    if expected_max == 0.0 or actual > expected_max * 2:
        severity = "critical"
        detail = (
            f"Null rate {actual * 100:.1f}% violates zero-null policy{stat_note}."
            if expected_max == 0.0
            else f"Null rate {actual * 100:.1f}% exceeds 2x acceptable threshold ({expected_max * 100:.1f}%){stat_note}."
        )
    else:
        severity = "warning"
        detail = (
            f"Null rate {actual * 100:.1f}% exceeds acceptable threshold "
            f"({expected_max * 100:.1f}%){stat_note}."
        )

    return AnomalyResult(
        asset_id=asset_id,
        signal_type="quality",
        is_anomalous=True,
        severity=severity,
        expected_value=f"<= {expected_max * 100:.1f}% null rate",
        observed_value=f"{actual * 100:.1f}% null rate",
        explanation=detail,
        detected_at=now,
    )


def detect_anomalies(
    asset_id: str,
    baseline: QualitySignalBaseline,
    recent_observations: list[QualitySignalObservation],
) -> list[AnomalyResult]:
    """Detect freshness, volume, schema, and quality anomalies against baseline & history."""
    if not recent_observations:
        return []

    sorted_obs = _sort_observations(recent_observations)
    latest = sorted_obs[-1]
    history = sorted_obs[:-1]
    now = datetime.now(timezone.utc)

    anomalies: list[AnomalyResult] = []
    for check in (
        _check_freshness(asset_id, baseline, latest, history, now),
        _check_volume(asset_id, baseline, latest, history, now),
        _check_schema(asset_id, baseline, latest, now),
        _check_quality(asset_id, baseline, latest, history, now),
    ):
        if check is not None:
            anomalies.append(check)

    if anomalies:
        iso_result = _isolation_forest_outlier_score(sorted_obs)
        if iso_result is not None and iso_result[0]:
            for item in anomalies:
                item.explanation = (
                    f"{item.explanation} [Multivariate IsolationForest outlier score: {iso_result[1]:.3f}]"
                )

    return anomalies


def _build_graph_maps(
    lineage_graph: LineageGraphResponse,
) -> tuple[
    dict[str, list[str]],
    dict[str, list[str]],
    dict[tuple[str, str], LineageEdge],
    dict[str, LineageNode],
]:
    upstream_map: dict[str, list[str]] = {}
    downstream_map: dict[str, list[str]] = {}
    edge_map: dict[tuple[str, str], LineageEdge] = {}
    node_map: dict[str, LineageNode] = {n.asset_id: n for n in lineage_graph.nodes}

    for edge in lineage_graph.edges:
        upstream_map.setdefault(edge.to_asset_id, []).append(edge.from_asset_id)
        downstream_map.setdefault(edge.from_asset_id, []).append(edge.to_asset_id)
        edge_map[(edge.from_asset_id, edge.to_asset_id)] = edge

    return upstream_map, downstream_map, edge_map, node_map


def _bfs_distances(
    start_id: str,
    adj_map: dict[str, list[str]],
    max_depth: int | None = None,
) -> dict[str, int]:
    distances: dict[str, int] = {start_id: 0}
    queue: deque[tuple[str, int]] = deque([(start_id, 0)])
    while queue:
        current_id, dist = queue.popleft()
        if max_depth is not None and dist >= max_depth:
            continue
        for nxt in adj_map.get(current_id, []):
            if nxt not in distances:
                distances[nxt] = dist + 1
                queue.append((nxt, dist + 1))
    return distances


def _cross_asset_signal_correlation(
    candidate_obs: list[QualitySignalObservation],
    target_obs: list[QualitySignalObservation],
    incident_type: IncidentType,
) -> tuple[str, float] | None:
    """Compute Pearson correlation between candidate and target time series when >= 4 points exist."""
    if len(candidate_obs) < 4 or len(target_obs) < 4:
        return None

    c_sorted = _sort_observations(candidate_obs)
    t_sorted = _sort_observations(target_obs)
    n = min(len(c_sorted), len(t_sorted))
    c_tail = c_sorted[-n:]
    t_tail = t_sorted[-n:]

    if incident_type == IncidentType.upstream_staleness:
        attr = "freshness_lag_minutes"
        label = "freshness lag"
    elif incident_type == IncidentType.volume_drop:
        attr = "row_count"
        label = "row volume"
    else:
        attr = "null_rate"
        label = "null rate"

    c_vals = [getattr(o, attr) for o in c_tail]
    t_vals = [getattr(o, attr) for o in t_tail]
    pairs = [(float(x), float(y)) for x, y in zip(c_vals, t_vals) if x is not None and y is not None]
    if len(pairs) < 4:
        return None

    x_arr = np.asarray([p[0] for p in pairs], dtype=float)
    y_arr = np.asarray([p[1] for p in pairs], dtype=float)
    if float(np.std(x_arr)) < 1e-9 or float(np.std(y_arr)) < 1e-9:
        return None

    corr = float(np.corrcoef(x_arr, y_arr)[0, 1])
    if math.isnan(corr):
        return None
    return label, round(corr, 3)


def rank_root_causes(
    incident_id: str,
    incident_type: IncidentType,
    target_asset_id: str,
    lineage_graph: LineageGraphResponse,
    baselines: dict[str, QualitySignalBaseline],
    recent_observations: dict[str, list[QualitySignalObservation]],
) -> list[RootCauseCandidate]:
    """Rank plausible root-cause candidates using DAG topology, anomalies, and pipeline status."""
    upstream_map, downstream_map, edge_map, node_map = _build_graph_maps(lineage_graph)

    upstream_dist = _bfs_distances(target_asset_id, upstream_map)
    downstream_dist = _bfs_distances(target_asset_id, downstream_map, max_depth=2)

    candidate_ids = list(upstream_dist.keys())
    for d_id in downstream_dist:
        if d_id not in upstream_dist:
            candidate_ids.append(d_id)

    # Detect anomalies across all candidate nodes first so causal origin check can inspect parents
    node_anomalies: dict[str, list[AnomalyResult]] = {}
    for asset_id in candidate_ids:
        if asset_id in baselines and asset_id in recent_observations:
            node_anomalies[asset_id] = detect_anomalies(
                asset_id, baselines[asset_id], recent_observations[asset_id]
            )
        else:
            node_anomalies[asset_id] = []

    aligned_signal = _INCIDENT_ALIGNED_SIGNAL.get(incident_type)
    scored_candidates: list[dict] = []

    for asset_id in candidate_ids:
        evidence: list[str] = []
        score = 0.42
        anomalies = node_anomalies.get(asset_id, [])
        is_upstream_or_target = asset_id in upstream_dist
        hop_dist = upstream_dist[asset_id] if is_upstream_or_target else downstream_dist[asset_id]

        # 1. Inspect outgoing edges (strongest pipeline failure signal for originators)
        has_failed_outgoing = False
        for child_id in downstream_map.get(asset_id, []):
            edge = edge_map.get((asset_id, child_id))
            if not edge:
                continue
            ts = edge.last_run_at.strftime("%Y-%m-%d %H:%M UTC") if edge.last_run_at else "unknown time"
            if edge.last_run_status == "failed":
                has_failed_outgoing = True
                evidence.append(
                    f"Downstream pipeline '{edge.pipeline_name}' (to {child_id}) failed at {ts}"
                )
                score += 0.28
            elif edge.last_run_status == "warning":
                has_failed_outgoing = True
                evidence.append(
                    f"Downstream pipeline '{edge.pipeline_name}' (to {child_id}) completed with warnings at {ts}"
                )
                score += 0.16

        # 2. Inspect incoming edges (useful context when upstream failed into this node)
        has_failed_incoming = False
        for parent_id in upstream_map.get(asset_id, []):
            edge = edge_map.get((parent_id, asset_id))
            if not edge:
                continue
            ts = edge.last_run_at.strftime("%Y-%m-%d %H:%M UTC") if edge.last_run_at else "unknown time"
            if edge.last_run_status == "failed":
                has_failed_incoming = True
                evidence.append(
                    f"Upstream pipeline '{edge.pipeline_name}' (from {parent_id}) failed at {ts}"
                )
                score += 0.10
            elif edge.last_run_status == "warning":
                has_failed_incoming = True
                evidence.append(
                    f"Upstream pipeline '{edge.pipeline_name}' (from {parent_id}) reported warning at {ts}"
                )
                score += 0.06

        # 3. Anomaly signals & incident-type alignment
        anomaly_bonus = 0.0
        for anomaly in anomalies:
            evidence.append(
                f"{anomaly.signal_type.capitalize()} anomaly ({anomaly.severity}): {anomaly.explanation}"
            )
            if anomaly.signal_type == aligned_signal:
                anomaly_bonus += 0.22 if anomaly.severity == "critical" else 0.14
            else:
                anomaly_bonus += 0.12 if anomaly.severity == "critical" else (0.07 if anomaly.severity == "warning" else 0.03)
        score += min(anomaly_bonus, 0.32)

        # 4. Cross-asset statistical correlation (when >= 4 aligned observations exist)
        if asset_id != target_asset_id and is_upstream_or_target:
            corr_result = _cross_asset_signal_correlation(
                recent_observations.get(asset_id, []),
                recent_observations.get(target_asset_id, []),
                incident_type,
            )
            if corr_result is not None and corr_result[1] >= 0.65:
                metric_label, r_val = corr_result
                evidence.append(
                    f"Statistical {metric_label} anomaly correlation r={r_val:.2f} with {target_asset_id}"
                )
                score += 0.08

        # 5. Causal origin vs downstream symptom adjustment (check full upstream ancestry)
        ancestor_ids = [
            anc_id for anc_id in _bfs_distances(asset_id, upstream_map) if anc_id != asset_id
        ]
        anomalous_ancestors = [anc for anc in ancestor_ids if node_anomalies.get(anc)]
        if (anomalies or has_failed_outgoing) and not anomalous_ancestors and not has_failed_incoming:
            score += 0.12  # Earliest failure point in the lineage chain
        elif anomalous_ancestors or has_failed_incoming:
            score -= 0.06  # Likely propagating an upstream failure

        # 6. Proximity / direction weighting
        if is_upstream_or_target:
            if hop_dist == 0:
                score += 0.06
            elif hop_dist == 1:
                score += 0.04
            elif hop_dist == 2:
                score += 0.02
        else:
            # Downstream-only nodes are secondary propagation candidates
            score -= 0.05 * hop_dist

        # Ensure non-empty observational evidence for nearby nodes without anomalies
        if not evidence and hop_dist <= 2:
            obs_list = _sort_observations(recent_observations.get(asset_id, []))
            if obs_list:
                latest_obs = obs_list[-1]
                if latest_obs.freshness_lag_minutes is not None:
                    evidence.append(
                        f"Observed freshness lag: {latest_obs.freshness_lag_minutes} minutes (no baseline violation)"
                    )
                if latest_obs.row_count is not None:
                    evidence.append(
                        f"Observed row count: {latest_obs.row_count} rows along dependency path"
                    )
            for child_id in downstream_map.get(asset_id, []):
                edge = edge_map.get((asset_id, child_id))
                if edge and edge.pipeline_name and edge.last_run_status:
                    evidence.append(
                        f"Pipeline '{edge.pipeline_name}' last run status: {edge.last_run_status}"
                    )

        if not evidence:
            continue

        node = node_map.get(asset_id)
        display_name = node.display_name if node else asset_id
        confidence = round(_clamp(score, 0.15, 0.95), 2)

        scored_candidates.append(
            {
                "asset_id": asset_id,
                "display_name": display_name,
                "evidence": evidence[:5],
                "confidence_score": confidence,
                "is_upstream_or_target": is_upstream_or_target,
                "hop_dist": hop_dist,
                "anomaly_count": len(anomalies),
                "has_failed_outgoing": has_failed_outgoing,
                "has_anomalous_parent": bool(anomalous_ancestors),
            }
        )

    scored_candidates.sort(
        key=lambda c: (
            -c["confidence_score"],
            0 if c["is_upstream_or_target"] else 1,
            c["hop_dist"],
            c["asset_id"],
        )
    )

    results: list[RootCauseCandidate] = []
    for rank, cand in enumerate(scored_candidates, start=1):
        role_parts: list[str] = []
        if cand["is_upstream_or_target"]:
            if cand["hop_dist"] == 0:
                role_parts.append("reported incident target")
            elif cand["hop_dist"] == 1:
                role_parts.append("direct upstream dependency")
            else:
                role_parts.append(f"{cand['hop_dist']}-hop upstream dependency")
        else:
            role_parts.append(f"{cand['hop_dist']}-hop downstream dependency")

        if cand["has_failed_outgoing"]:
            role_parts.append("outgoing pipeline failure/warning observed")
        if cand["anomaly_count"] > 0:
            role_parts.append(f"{cand['anomaly_count']} anomaly signal(s) detected")
        if not cand["has_anomalous_parent"] and (cand["anomaly_count"] > 0 or cand["has_failed_outgoing"]):
            role_parts.append("earliest anomalous node in dependency chain")

        reasoning = (
            f"Ranked #{rank} ({', '.join(role_parts)}) supported by "
            f"{len(cand['evidence'])} evidence item(s) for {incident_type.value} incident {incident_id}."
        )

        results.append(
            RootCauseCandidate(
                asset_id=cand["asset_id"],
                display_name=cand["display_name"],
                plausibility_rank=rank,
                confidence_score=cand["confidence_score"],
                evidence=cand["evidence"],
                uncertainty_note=UNCERTAINTY_NOTE,
                reasoning=reasoning,
            )
        )

    return results


def propagate_downstream_impact(
    target_asset_id: str,
    incident_type: IncidentType,
    lineage_graph: LineageGraphResponse,
) -> list[ImpactedAsset]:
    """Propagate downstream impact across the lineage DAG with hop distance and asset criticality."""
    _, downstream_map, _, node_map = _build_graph_maps(lineage_graph)

    visited = {target_asset_id}
    queue: deque[tuple[str, int, list[str]]] = deque([(target_asset_id, 0, [target_asset_id])])
    impact_records: list[tuple[int, int, ImpactedAsset]] = []

    incident_effect_map = {
        IncidentType.upstream_staleness: "may display or consume stale data until upstream refresh recovers",
        IncidentType.volume_drop: "may suffer incomplete records or skewed aggregates from upstream volume drop",
        IncidentType.schema_drift: "may experience parsing failures or null spikes from upstream schema drift",
    }
    effect_phrase = incident_effect_map.get(
        incident_type, "may be degraded by upstream operational incident"
    )

    while queue:
        current_id, dist, path = queue.popleft()
        for next_id in downstream_map.get(current_id, []):
            if next_id in visited:
                continue
            visited.add(next_id)
            next_dist = dist + 1
            next_path = path + [next_id]
            queue.append((next_id, next_dist, next_path))

            node = node_map.get(next_id)
            display_name = node.display_name if node else next_id
            asset_type = node.asset_type if node else "table"

            impact_type = "direct" if next_dist == 1 else "indirect_downstream"
            if asset_type in ("dashboard", "report"):
                severity = "critical"
                role_note = f"Executive/reporting asset ({asset_type})"
            elif next_dist <= 2:
                severity = "high"
                role_note = (
                    f"Direct downstream {asset_type}"
                    if next_dist == 1
                    else f"Indirect {next_dist}-hop downstream {asset_type}"
                )
            else:
                severity = "medium"
                role_note = f"Indirect {next_dist}-hop downstream {asset_type}"

            path_str = " -> ".join(next_path)
            explanation = f"{role_note} via lineage ({path_str}); {effect_phrase}."

            impact_records.append(
                (
                    next_dist,
                    -_SEVERITY_ORDER.get(severity, 0),
                    ImpactedAsset(
                        asset_id=next_id,
                        display_name=display_name,
                        impact_type=impact_type,
                        severity=severity,
                        explanation=explanation,
                    ),
                )
            )

    impact_records.sort(key=lambda item: (item[0], item[1], item[2].asset_id))
    return [item[2] for item in impact_records]


def _score_freshness(
    baseline: QualitySignalBaseline | None,
    latest: QualitySignalObservation | None,
) -> float:
    if not baseline or not latest:
        return 0.5
    expected = baseline.expected_refresh_interval_minutes
    actual = latest.freshness_lag_minutes
    if not expected or actual is None:
        return 0.5
    if actual <= expected:
        return 1.0
    # Smooth exponential decay for lag beyond expected interval
    excess_ratio = (actual - expected) / expected
    return round(_clamp(math.exp(-0.9 * excess_ratio)), 4)


def _score_quality(
    baseline: QualitySignalBaseline | None,
    latest: QualitySignalObservation | None,
) -> float:
    if not baseline or not latest:
        return 0.5

    score = 0.95

    # Null rate penalty
    if baseline.expected_null_rate_max is not None and latest.null_rate is not None:
        exp_max = baseline.expected_null_rate_max
        actual_null = latest.null_rate
        if actual_null > exp_max:
            if exp_max == 0.0:
                score = min(score, round(_clamp(0.4 - actual_null), 4))
            elif actual_null <= exp_max * 2:
                score = min(score, round(_clamp(1.0 - (actual_null - exp_max) / exp_max), 4))
            else:
                score = min(score, round(_clamp(0.3 - (actual_null - exp_max * 2) / (exp_max * 10)), 4))

    # Schema drift penalty
    expected_cols = baseline.expected_column_names or []
    actual_cols = latest.actual_column_names or []
    names_mismatch = bool(expected_cols and actual_cols and set(expected_cols) != set(actual_cols))
    count_mismatch = (
        baseline.expected_column_count is not None
        and latest.actual_column_count is not None
        and latest.actual_column_count != baseline.expected_column_count
    )
    if latest.schema_drift or names_mismatch or count_mismatch:
        score = min(score, 0.2)

    # Volume range penalty
    if latest.row_count is not None:
        min_exp = baseline.expected_row_count_min
        if min_exp and latest.row_count < min_exp * 0.5:
            score = min(score, 0.3)
        elif min_exp and latest.row_count < min_exp:
            score = min(score, 0.6)

    return round(_clamp(score), 4)


def evaluate_trust_for_purpose(
    asset_id: str,
    intended_use: IntendedUse,
    baseline: QualitySignalBaseline | None,
    recent_observations: list[QualitySignalObservation],
    active_incidents_count: int,
    governance_compliance_score: float,
) -> TrustAssessmentResponse:
    """Evaluate explainable, purpose-aware trust score across 4 contributing dimensions."""
    sorted_obs = _sort_observations(recent_observations) if recent_observations else []
    latest = sorted_obs[-1] if sorted_obs else None

    freshness_score = _score_freshness(baseline, latest)
    quality_score = _score_quality(baseline, latest)
    lineage_provenance_score = (
        0.85
        if active_incidents_count <= 0
        else round(_clamp(0.85 - 0.10 * active_incidents_count, low=0.45, high=0.85), 4)
    )
    governance_status_score = round(_clamp(float(governance_compliance_score)), 4)

    dimensions = TrustDimensionScore(
        freshness=freshness_score,
        quality=quality_score,
        lineage_provenance=lineage_provenance_score,
        governance_status=governance_status_score,
    )

    weights = PURPOSE_WEIGHTS[intended_use]
    raw_trust_score = (
        dimensions.freshness * weights["freshness"]
        + dimensions.quality * weights["quality"]
        + dimensions.lineage_provenance * weights["lineage_provenance"]
        + dimensions.governance_status * weights["governance_status"]
    )

    if active_incidents_count > 0:
        hypothetical_before = (
            0.95 * weights["freshness"]
            + 0.95 * weights["quality"]
            + 0.85 * weights["lineage_provenance"]
            + governance_status_score * weights["governance_status"]
        )
        trust_score_before_incidents = round(_clamp(hypothetical_before), 4)
        multiplier = INCIDENT_MULTIPLIERS[intended_use]
        trust_score = round(_clamp(raw_trust_score * multiplier), 4)
    else:
        trust_score = round(_clamp(raw_trust_score), 4)
        trust_score_before_incidents = trust_score

    if active_incidents_count > 0:
        explanation = (
            f"Trust score ({trust_score:.2f}) degraded for {intended_use.value} due to "
            f"{active_incidents_count} active incident(s). Dimension breakdown: "
            f"freshness={dimensions.freshness:.2f} (weight {weights['freshness']:.0%}), "
            f"quality={dimensions.quality:.2f} (weight {weights['quality']:.0%}), "
            f"lineage_provenance={dimensions.lineage_provenance:.2f} (weight {weights['lineage_provenance']:.0%}), "
            f"governance_status={dimensions.governance_status:.2f} (weight {weights['governance_status']:.0%}). "
            f"Estimated score without active incidents: {trust_score_before_incidents:.2f}."
        )
    else:
        explanation = (
            f"No active incidents impacting {asset_id} for {intended_use.value}. "
            f"Dimension scores: freshness={dimensions.freshness:.2f}, "
            f"quality={dimensions.quality:.2f}, "
            f"lineage_provenance={dimensions.lineage_provenance:.2f}, "
            f"governance_status={dimensions.governance_status:.2f}."
        )

    return TrustAssessmentResponse(
        asset_id=asset_id,
        display_name=asset_id,
        intended_use=intended_use,
        trust_score=trust_score,
        dimensions=dimensions,
        active_incidents_count=active_incidents_count,
        explanation=explanation,
        trust_score_before_incidents=trust_score_before_incidents,
    )
