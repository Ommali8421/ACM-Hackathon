"""In-memory repository implementation using dictionaries and lists."""
import copy
from datetime import datetime, timezone
from collections import deque

from app.repositories.base import BaseRepository
from app.schemas.asset import AssetSummary, AssetDetail
from app.schemas.lineage import LineageNode, LineageEdge, LineageGraphResponse
from app.schemas.observability import QualitySignalBaseline, QualitySignalObservation, AnomalyResult
from app.schemas.incident import InjectIncidentRequest, ActiveIncident, DiagnosisResponse
from app.schemas.governance import SuggestedFinding, GovernanceReviewRequest, GovernanceReviewRecord, AuditLogEntry
from app.data.seed_estate import (
    build_assets,
    build_lineage_edges,
    build_baselines,
    build_observations,
    build_initial_findings,
)


class InMemoryRepository(BaseRepository):
    """In-memory repository using dicts/lists with deepcopy for immutability."""
    
    def __init__(self):
        self._assets: dict[str, AssetDetail] = {}
        self._lineage_edges: list[LineageEdge] = []
        self._baselines: dict[str, QualitySignalBaseline] = {}
        self._observations: dict[str, list[QualitySignalObservation]] = {}  # asset_id -> list
        self._incidents: dict[str, ActiveIncident] = {}
        self._diagnoses: dict[str, DiagnosisResponse] = {}  # incident_id -> diagnosis
        self._findings: dict[str, SuggestedFinding] = {}
        self._audit_log: list[AuditLogEntry] = []
    
    async def seed(self) -> None:
        """Seed repository with synthetic estate data."""
        # Assets
        for asset in build_assets():
            self._assets[asset.asset_id] = asset
        
        # Lineage edges
        self._lineage_edges = build_lineage_edges()
        
        # Baselines
        self._baselines = build_baselines()
        
        # Observations
        self._observations = build_observations()
        
        # Initial governance findings (always pending)
        for finding in build_initial_findings():
            self._findings[finding.finding_id] = finding
            # Add audit log entry for finding creation
            audit_entry = AuditLogEntry(
                entry_id=f"audit_{finding.finding_id}_created",
                action="finding_created",
                actor="AI Governance Agent",
                asset_id=finding.asset_id,
                finding_id=finding.finding_id,
                details=f"AI-detected {finding.finding_type}: {finding.title}",
                timestamp=finding.detected_at,
            )
            self._audit_log.append(audit_entry)
    
    # ========== Asset Management ==========
    
    async def list_assets(self) -> list[AssetSummary]:
        """List all data assets (summary view)."""
        return [
            AssetSummary(
                asset_id=asset.asset_id,
                asset_type=asset.asset_type,
                display_name=asset.display_name,
                description=asset.description,
                owner=asset.owner,
                tags=copy.deepcopy(asset.tags),
                created_at=asset.created_at,
                updated_at=asset.updated_at,
            )
            for asset in self._assets.values()
        ]
    
    async def get_asset(self, asset_id: str) -> AssetDetail | None:
        """Get detailed asset information by ID."""
        asset = self._assets.get(asset_id)
        return copy.deepcopy(asset) if asset else None
    
    async def create_asset(self, asset: AssetDetail) -> AssetDetail:
        """Create a new data asset."""
        self._assets[asset.asset_id] = copy.deepcopy(asset)
        return copy.deepcopy(asset)
    
    async def update_asset(self, asset_id: str, asset: AssetDetail) -> AssetDetail | None:
        """Update an existing asset."""
        if asset_id not in self._assets:
            return None
        self._assets[asset_id] = copy.deepcopy(asset)
        return copy.deepcopy(asset)
    
    # ========== Lineage Management ==========
    
    async def get_lineage_graph(
        self, 
        asset_id: str, 
        depth_upstream: int = 2, 
        depth_downstream: int = 2
    ) -> LineageGraphResponse | None:
        """Get lineage graph for an asset with configurable depth using BFS traversal."""
        if asset_id not in self._assets:
            return None
        
        # Build adjacency lists
        upstream_map: dict[str, list[str]] = {}  # to -> [from, ...]
        downstream_map: dict[str, list[str]] = {}  # from -> [to, ...]
        edge_map: dict[tuple[str, str], LineageEdge] = {}
        
        for edge in self._lineage_edges:
            downstream_map.setdefault(edge.from_asset_id, []).append(edge.to_asset_id)
            upstream_map.setdefault(edge.to_asset_id, []).append(edge.from_asset_id)
            edge_map[(edge.from_asset_id, edge.to_asset_id)] = edge
        
        # BFS upstream
        visited_nodes = {asset_id}
        visited_edges = set()
        
        if depth_upstream > 0:
            queue = deque([(asset_id, 0)])
            while queue:
                current_id, depth = queue.popleft()
                if depth >= depth_upstream:
                    continue
                for upstream_id in upstream_map.get(current_id, []):
                    visited_nodes.add(upstream_id)
                    visited_edges.add((upstream_id, current_id))
                    if depth + 1 < depth_upstream:
                        queue.append((upstream_id, depth + 1))
        
        # BFS downstream
        if depth_downstream > 0:
            queue = deque([(asset_id, 0)])
            while queue:
                current_id, depth = queue.popleft()
                if depth >= depth_downstream:
                    continue
                for downstream_id in downstream_map.get(current_id, []):
                    visited_nodes.add(downstream_id)
                    visited_edges.add((current_id, downstream_id))
                    if depth + 1 < depth_downstream:
                        queue.append((downstream_id, depth + 1))
        
        # Build response
        nodes = []
        for node_id in visited_nodes:
            if node_id in self._assets:
                asset = self._assets[node_id]
                nodes.append(LineageNode(
                    asset_id=asset.asset_id,
                    display_name=asset.display_name,
                    asset_type=asset.asset_type,
                    owner=asset.owner,
                ))
        
        edges = [copy.deepcopy(edge_map[edge_key]) for edge_key in visited_edges]
        
        return LineageGraphResponse(
            root_asset_id=asset_id,
            nodes=nodes,
            edges=edges,
            depth_upstream=depth_upstream,
            depth_downstream=depth_downstream,
        )
    
    async def add_lineage_edge(
        self, 
        from_asset_id: str, 
        to_asset_id: str,
        pipeline_name: str | None = None,
        pipeline_schedule: str | None = None,
        last_run_status: str | None = None,
        last_run_at: datetime | None = None
    ) -> LineageEdge:
        """Add a lineage dependency edge."""
        edge = LineageEdge(
            from_asset_id=from_asset_id,
            to_asset_id=to_asset_id,
            pipeline_name=pipeline_name,
            pipeline_schedule=pipeline_schedule,
            last_run_status=last_run_status,
            last_run_at=last_run_at,
        )
        self._lineage_edges.append(copy.deepcopy(edge))
        return copy.deepcopy(edge)
    
    async def update_lineage_edge_status(
        self,
        from_asset_id: str,
        to_asset_id: str,
        last_run_status: str,
        last_run_at: datetime
    ) -> LineageEdge | None:
        """Update the execution status of an existing lineage edge."""
        for edge in self._lineage_edges:
            if edge.from_asset_id == from_asset_id and edge.to_asset_id == to_asset_id:
                edge.last_run_status = last_run_status
                edge.last_run_at = last_run_at
                return copy.deepcopy(edge)
        return None
    
    # ========== Observability: Baselines & Observations ==========
    
    async def create_baseline(self, baseline: QualitySignalBaseline) -> QualitySignalBaseline:
        """Create or update quality signal baseline for an asset."""
        self._baselines[baseline.asset_id] = copy.deepcopy(baseline)
        return copy.deepcopy(baseline)
    
    async def get_baseline(self, asset_id: str) -> QualitySignalBaseline | None:
        """Get quality signal baseline for an asset."""
        baseline = self._baselines.get(asset_id)
        return copy.deepcopy(baseline) if baseline else None
    
    async def record_observation(self, observation: QualitySignalObservation) -> QualitySignalObservation:
        """Record a quality signal observation."""
        if observation.asset_id not in self._observations:
            self._observations[observation.asset_id] = []
        self._observations[observation.asset_id].append(copy.deepcopy(observation))
        # Keep only last 100 observations per asset
        self._observations[observation.asset_id] = self._observations[observation.asset_id][-100:]
        return copy.deepcopy(observation)
    
    async def get_observations(
        self, 
        asset_id: str, 
        limit: int = 100
    ) -> list[QualitySignalObservation]:
        """Get recent observations for an asset."""
        observations = self._observations.get(asset_id, [])
        return copy.deepcopy(observations[-limit:])
    
    # ========== Incident Management ==========
    
    async def inject_incident(self, request: InjectIncidentRequest) -> ActiveIncident:
        """Inject a simulated incident."""
        incident_id = f"inc_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        incident = ActiveIncident(
            incident_id=incident_id,
            incident_type=request.incident_type,
            target_asset_id=request.target_asset_id,
            description=request.description,
            injected_at=datetime.now(timezone.utc),
            resolved_at=None,
            is_active=True,
        )
        self._incidents[incident_id] = copy.deepcopy(incident)
        return copy.deepcopy(incident)
    
    async def get_incident(self, incident_id: str) -> ActiveIncident | None:
        """Get incident by ID."""
        incident = self._incidents.get(incident_id)
        return copy.deepcopy(incident) if incident else None
    
    async def list_active_incidents(self) -> list[ActiveIncident]:
        """List all active (unresolved) incidents."""
        return copy.deepcopy([inc for inc in self._incidents.values() if inc.is_active])
    
    async def resolve_incident(self, incident_id: str) -> ActiveIncident | None:
        """Mark an incident as resolved."""
        if incident_id not in self._incidents:
            return None
        incident = self._incidents[incident_id]
        incident.is_active = False
        incident.resolved_at = datetime.now(timezone.utc)
        return copy.deepcopy(incident)
    
    async def store_diagnosis(self, diagnosis: DiagnosisResponse) -> DiagnosisResponse:
        """Store a diagnosis result (for future retrieval/audit)."""
        self._diagnoses[diagnosis.incident_id] = copy.deepcopy(diagnosis)
        return copy.deepcopy(diagnosis)
    
    # ========== Governance: Findings & Reviews ==========
    
    async def create_finding(self, finding: SuggestedFinding) -> SuggestedFinding:
        """Create a new governance finding (always starts as 'pending')."""
        self._findings[finding.finding_id] = copy.deepcopy(finding)
        
        # Add audit log entry
        audit_entry = AuditLogEntry(
            entry_id=f"audit_{finding.finding_id}_created_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
            action="finding_created",
            actor="AI Governance Agent",
            asset_id=finding.asset_id,
            finding_id=finding.finding_id,
            details=f"AI-detected {finding.finding_type}: {finding.title}",
            timestamp=finding.detected_at,
        )
        self._audit_log.append(audit_entry)
        
        return copy.deepcopy(finding)
    
    async def get_finding(self, finding_id: str) -> SuggestedFinding | None:
        """Get a governance finding by ID."""
        finding = self._findings.get(finding_id)
        return copy.deepcopy(finding) if finding else None
    
    async def list_findings(
        self, 
        asset_id: str | None = None,
        status: str | None = None
    ) -> list[SuggestedFinding]:
        """List governance findings, optionally filtered by asset or status."""
        findings = self._findings.values()
        
        if asset_id:
            findings = [f for f in findings if f.asset_id == asset_id]
        
        if status:
            findings = [f for f in findings if f.status.value == status]
        
        return copy.deepcopy(list(findings))
    
    async def review_finding(
        self, 
        finding_id: str, 
        review: GovernanceReviewRequest
    ) -> GovernanceReviewRecord | None:
        """Record human review decision for a finding."""
        if finding_id not in self._findings:
            return None
        
        finding = self._findings[finding_id]
        now = datetime.now(timezone.utc)
        
        # Update finding
        finding.status = review.decision
        finding.reviewed_at = now
        finding.reviewed_by = review.reviewer_name
        finding.review_note = review.note
        
        # Add audit log entry
        audit_entry = AuditLogEntry(
            entry_id=f"audit_{finding_id}_reviewed_{now.strftime('%Y%m%d%H%M%S')}",
            action="finding_reviewed",
            actor=review.reviewer_name,
            asset_id=finding.asset_id,
            finding_id=finding_id,
            details=f"Finding {review.decision.value}: {review.note}",
            timestamp=now,
        )
        self._audit_log.append(audit_entry)
        
        # Return review record
        return GovernanceReviewRecord(
            finding_id=finding.finding_id,
            asset_id=finding.asset_id,
            finding_type=finding.finding_type,
            title=finding.title,
            status=finding.status,
            reviewed_at=now,
            reviewed_by=review.reviewer_name,
            review_note=review.note,
        )
    
    async def add_audit_log_entry(self, entry: AuditLogEntry) -> AuditLogEntry:
        """Add an entry to the governance audit log."""
        self._audit_log.append(copy.deepcopy(entry))
        return copy.deepcopy(entry)
    
    async def get_audit_log(
        self,
        asset_id: str | None = None,
        action: str | None = None,
        actor: str | None = None,
        finding_id: str | None = None,
        limit: int = 100
    ) -> list[AuditLogEntry]:
        """Get governance audit log entries with optional filters."""
        entries = self._audit_log
        
        # Apply filters
        if asset_id:
            entries = [e for e in entries if e.asset_id == asset_id]
        
        if action:
            entries = [e for e in entries if e.action == action]
        
        if actor:
            # Case-insensitive substring match
            actor_lower = actor.lower()
            entries = [e for e in entries if actor_lower in e.actor.lower()]
        
        if finding_id:
            entries = [e for e in entries if e.finding_id == finding_id]
        
        # Return most recent entries first
        return copy.deepcopy(sorted(entries, key=lambda e: e.timestamp, reverse=True)[:limit])
    
    # ========== Extended Lineage & Diagnosis ==========
    
    async def get_full_lineage_graph(self) -> LineageGraphResponse:
        """Get complete lineage graph for entire data estate."""
        nodes = []
        for asset in self._assets.values():
            nodes.append(LineageNode(
                asset_id=asset.asset_id,
                display_name=asset.display_name,
                asset_type=asset.asset_type,
                owner=asset.owner,
            ))
        
        edges = copy.deepcopy(self._lineage_edges)
        
        return LineageGraphResponse(
            root_asset_id="",  # Empty string indicates full estate
            nodes=nodes,
            edges=edges,
            depth_upstream=0,
            depth_downstream=0,
        )
    
    async def get_diagnosis(self, incident_id: str) -> DiagnosisResponse | None:
        """Get stored diagnosis result by incident ID."""
        diagnosis = self._diagnoses.get(incident_id)
        return copy.deepcopy(diagnosis) if diagnosis else None
    
    # ========== Admin Operations ==========
    
    async def reset_all_state(self) -> None:
        """Reset all data (for development/testing only)."""
        self._assets.clear()
        self._lineage_edges.clear()
        self._baselines.clear()
        self._observations.clear()
        self._incidents.clear()
        self._diagnoses.clear()
        self._findings.clear()
        self._audit_log.clear()
        
        # Re-seed with fresh data
        await self.seed()
