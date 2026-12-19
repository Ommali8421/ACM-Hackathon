"""Incident simulation service for deterministic scenario injection."""
from datetime import datetime, timezone, timedelta

from app.repositories.base import BaseRepository
from app.schemas.incident import InjectIncidentRequest, ActiveIncident, DiagnosisResponse, IncidentType
from app.schemas.observability import QualitySignalObservation
from app.schemas.governance import SuggestedFinding, FindingStatus, AuditLogEntry
from app.ml import engine


class IncidentSimulatorService:
    """
    Service for injecting deterministic incident scenarios.
    
    Handles:
    1. Inject incident and persist via repository
    2. Simulate anomalous observations across affected assets
    3. Update pipeline execution status
    4. Run ML engine for RCA and impact propagation
    5. Store diagnosis
    6. Create governance finding (always pending, never auto-approved)
    7. Add audit log entry
    """
    
    def __init__(self, repo: BaseRepository):
        self.repo = repo
    
    async def inject_incident(
        self,
        request: InjectIncidentRequest
    ) -> tuple[ActiveIncident, DiagnosisResponse, str]:
        """
        Inject incident scenario and return (incident, diagnosis, finding_id).
        
        Returns:
            Tuple of (ActiveIncident, DiagnosisResponse, created_finding_id)
        """
        now = datetime.now(timezone.utc)
        
        # Determine default target if not specified
        if request.incident_type == IncidentType.upstream_staleness:
            target_asset_id = request.target_asset_id or "raw_orders_db"
        elif request.incident_type == IncidentType.volume_drop:
            target_asset_id = request.target_asset_id or "stg_order_events"
        elif request.incident_type == IncidentType.schema_drift:
            target_asset_id = request.target_asset_id or "raw_orders_db"
        else:
            target_asset_id = request.target_asset_id
        
        # 1. Persist the incident
        incident = await self.repo.inject_incident(InjectIncidentRequest(
            incident_type=request.incident_type,
            target_asset_id=target_asset_id,
            description=request.description,
        ))
        
        # 2. Simulate anomalous observations based on incident type
        if request.incident_type == IncidentType.upstream_staleness:
            await self._simulate_staleness_incident(target_asset_id, now)
        elif request.incident_type == IncidentType.volume_drop:
            await self._simulate_volume_drop_incident(target_asset_id, now)
        elif request.incident_type == IncidentType.schema_drift:
            await self._simulate_schema_drift_incident(target_asset_id, now)
        
        # 3. Run ML engine for diagnosis
        lineage = await self.repo.get_full_lineage_graph()
        
        # Gather baselines and observations for all assets
        baselines = {}
        observations = {}
        for node in lineage.nodes:
            baseline = await self.repo.get_baseline(node.asset_id)
            if baseline:
                baselines[node.asset_id] = baseline
            obs = await self.repo.get_observations(node.asset_id, limit=10)
            if obs:
                observations[node.asset_id] = obs
        
        # Rank root causes
        root_causes = engine.rank_root_causes(
            incident_id=incident.incident_id,
            incident_type=request.incident_type,
            target_asset_id=target_asset_id,
            lineage_graph=lineage,
            baselines=baselines,
            recent_observations=observations,
        )
        
        # Propagate downstream impact
        impacted_assets = engine.propagate_downstream_impact(
            target_asset_id=target_asset_id,
            incident_type=request.incident_type,
            lineage_graph=lineage,
        )
        
        # Build diagnosis response
        diagnosis = DiagnosisResponse(
            incident_id=incident.incident_id,
            incident_type=request.incident_type,
            target_asset_id=target_asset_id,
            root_cause_candidates=root_causes,
            impacted_assets=impacted_assets,
            diagnosed_at=now,
        )
        
        # 4. Store diagnosis
        await self.repo.store_diagnosis(diagnosis)
        
        # 5. Create governance finding (ALWAYS pending, never auto-approved)
        # Find the most critical impacted asset
        critical_impacted = None
        for imp in impacted_assets:
            if imp.severity == "critical":
                critical_impacted = imp
                break
        
        if not critical_impacted and impacted_assets:
            critical_impacted = impacted_assets[0]
        
        finding_asset_id = critical_impacted.asset_id if critical_impacted else target_asset_id
        finding_id = f"finding_incident_{incident.incident_id}_{now.strftime('%Y%m%d%H%M%S')}"
        
        finding = SuggestedFinding(
            finding_id=finding_id,
            asset_id=finding_asset_id,
            finding_type="quality_alert",
            severity="critical" if critical_impacted and critical_impacted.severity == "critical" else "warning",
            title=f"Active {request.incident_type.value} incident affecting {finding_asset_id}",
            description=f"Incident {incident.incident_id} has degraded trust and data quality for {finding_asset_id}. "
                       f"Root cause analysis identified {len(root_causes)} potential origin(s). "
                       f"Recommended: Review incident diagnosis and restore upstream data pipeline.",
            suggested_action=f"Investigate root cause #{1} ({root_causes[0].asset_id if root_causes else 'N/A'}) and restore data pipeline operations.",
            status=FindingStatus.pending,  # ALWAYS pending per Human-in-the-Loop rule
            detected_at=now,
            reviewed_at=None,
            reviewed_by=None,
            review_note=None,
        )
        
        await self.repo.create_finding(finding)
        
        # 6. Add audit log entry
        audit_entry = AuditLogEntry(
            entry_id=f"audit_incident_{incident.incident_id}_{now.strftime('%Y%m%d%H%M%S')}",
            action="incident_injected",
            actor="Incident Simulator",
            asset_id=target_asset_id,
            finding_id=finding_id,
            details=f"Injected {request.incident_type.value} incident on {target_asset_id}. Diagnosis: {len(root_causes)} root cause candidate(s), {len(impacted_assets)} impacted asset(s).",
            timestamp=now,
        )
        await self.repo.add_audit_log_entry(audit_entry)
        
        return incident, diagnosis, finding_id
    
    async def _simulate_staleness_incident(self, target_asset_id: str, now: datetime):
        """Simulate upstream_staleness scenario on raw_orders_db."""
        # Record stale observation on raw_orders_db
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="raw_orders_db",
            observed_at=now,
            freshness_lag_minutes=210,  # 3.5 hours stale (expected: 15 mins)
            row_count=98500,
            schema_drift=False,
            actual_column_count=5,
            actual_column_names=["order_id", "customer_email", "order_total_usd", "order_status", "created_at"],
            null_rate=0.005,
        ))
        
        # Mark pipeline failed
        await self.repo.update_lineage_edge_status(
            from_asset_id="raw_orders_db",
            to_asset_id="stg_order_events",
            last_run_status="failed",
            last_run_at=now - timedelta(hours=3),
        )
        
        # Propagate staleness downstream
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="stg_order_events",
            observed_at=now,
            freshness_lag_minutes=200,
            row_count=97800,
            schema_drift=False,
            actual_column_count=6,
            actual_column_names=["order_id", "customer_id_hash", "order_total_usd", "order_status", "event_timestamp", "is_duplicate"],
            null_rate=0.002,
        ))
        
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="fact_daily_revenue",
            observed_at=now,
            freshness_lag_minutes=180,
            row_count=548,
            schema_drift=False,
            actual_column_count=5,
            actual_column_names=["revenue_date", "total_orders", "total_revenue_usd", "avg_order_value_usd", "unique_customers"],
            null_rate=0.0,
        ))
        
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="exec_finance_dashboard",
            observed_at=now,
            freshness_lag_minutes=180,
            row_count=None,
            schema_drift=False,
            actual_column_count=0,
            actual_column_names=[],
            null_rate=None,
        ))
        
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="ml_churn_features",
            observed_at=now,
            freshness_lag_minutes=240,
            row_count=23400,
            schema_drift=False,
            actual_column_count=6,
            actual_column_names=["customer_id_hash", "total_spend_30d", "total_spend_90d", "days_since_last_order", "order_frequency_30d", "feature_timestamp"],
            null_rate=0.0,
        ))
    
    async def _simulate_volume_drop_incident(self, target_asset_id: str, now: datetime):
        """Simulate volume_drop scenario on stg_order_events."""
        # Record volume drop on stg_order_events (~65% drop)
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="stg_order_events",
            observed_at=now,
            freshness_lag_minutes=10,
            row_count=34000,  # Normal: ~97k, now: 34k (65% drop)
            schema_drift=False,
            actual_column_count=6,
            actual_column_names=["order_id", "customer_id_hash", "order_total_usd", "order_status", "event_timestamp", "is_duplicate"],
            null_rate=0.002,
        ))
        
        # Mark pipeline with warning
        await self.repo.update_lineage_edge_status(
            from_asset_id="stg_order_events",
            to_asset_id="fact_daily_revenue",
            last_run_status="warning",
            last_run_at=now - timedelta(minutes=30),
        )
        
        # Propagate volume drop downstream
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="fact_daily_revenue",
            observed_at=now,
            freshness_lag_minutes=50,
            row_count=548,  # Row count might not change (daily aggregates)
            schema_drift=False,
            actual_column_count=5,
            actual_column_names=["revenue_date", "total_orders", "total_revenue_usd", "avg_order_value_usd", "unique_customers"],
            null_rate=0.0,
        ))
        
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="exec_finance_dashboard",
            observed_at=now,
            freshness_lag_minutes=35,
            row_count=None,
            schema_drift=False,
            actual_column_count=0,
            actual_column_names=[],
            null_rate=None,
        ))
    
    async def _simulate_schema_drift_incident(self, target_asset_id: str, now: datetime):
        """Simulate schema_drift scenario on raw_orders_db."""
        # Record schema drift on raw_orders_db (column renamed)
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="raw_orders_db",
            observed_at=now,
            freshness_lag_minutes=12,
            row_count=98500,
            schema_drift=True,
            actual_column_count=5,
            actual_column_names=["order_id", "customer_email", "total_amount_cents", "order_status", "created_at"],  # order_total_usd renamed
            null_rate=0.005,
        ))
        
        # Mark pipeline failed
        await self.repo.update_lineage_edge_status(
            from_asset_id="raw_orders_db",
            to_asset_id="stg_order_events",
            last_run_status="failed",
            last_run_at=now - timedelta(minutes=20),
        )
        
        # Propagate null rate spike downstream (missing column causes nulls)
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="fact_daily_revenue",
            observed_at=now,
            freshness_lag_minutes=60,
            row_count=548,
            schema_drift=False,
            actual_column_count=5,
            actual_column_names=["revenue_date", "total_orders", "total_revenue_usd", "avg_order_value_usd", "unique_customers"],
            null_rate=0.35,  # Spike due to missing upstream data
        ))
        
        await self.repo.record_observation(QualitySignalObservation(
            asset_id="exec_finance_dashboard",
            observed_at=now,
            freshness_lag_minutes=65,
            row_count=None,
            schema_drift=False,
            actual_column_count=0,
            actual_column_names=[],
            null_rate=None,
        ))
