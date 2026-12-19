"""Abstract base repository defining all data access methods."""
from abc import ABC, abstractmethod
from datetime import datetime

from app.schemas.asset import AssetSummary, AssetDetail
from app.schemas.lineage import LineageNode, LineageEdge, LineageGraphResponse
from app.schemas.observability import QualitySignalBaseline, QualitySignalObservation, AnomalyResult
from app.schemas.incident import InjectIncidentRequest, ActiveIncident, DiagnosisResponse
from app.schemas.governance import SuggestedFinding, GovernanceReviewRequest, GovernanceReviewRecord, AuditLogEntry


class BaseRepository(ABC):
    """
    Abstract repository interface for all data access operations.
    
    Implementations:
    - MemoryRepository: In-memory storage using dicts/lists (STORAGE_BACKEND=memory)
    - SqlRepository: SQLAlchemy-based storage (STORAGE_BACKEND=sql, implemented by Neel)
    
    All routes and services MUST depend on this interface, never on concrete implementations.
    """
    
    # ========== Asset Management ==========
    
    @abstractmethod
    async def list_assets(self) -> list[AssetSummary]:
        """List all data assets (summary view)."""
        pass
    
    @abstractmethod
    async def get_asset(self, asset_id: str) -> AssetDetail | None:
        """Get detailed asset information by ID."""
        pass
    
    @abstractmethod
    async def create_asset(self, asset: AssetDetail) -> AssetDetail:
        """Create a new data asset."""
        pass
    
    @abstractmethod
    async def update_asset(self, asset_id: str, asset: AssetDetail) -> AssetDetail | None:
        """Update an existing asset."""
        pass
    
    # ========== Lineage Management ==========
    
    @abstractmethod
    async def get_lineage_graph(
        self, 
        asset_id: str, 
        depth_upstream: int = 2, 
        depth_downstream: int = 2
    ) -> LineageGraphResponse | None:
        """Get lineage graph for an asset with configurable depth."""
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def update_lineage_edge_status(
        self,
        from_asset_id: str,
        to_asset_id: str,
        last_run_status: str,
        last_run_at: datetime
    ) -> LineageEdge | None:
        """Update the execution status of an existing lineage edge."""
        pass
    
    # ========== Observability: Baselines & Observations ==========
    
    @abstractmethod
    async def create_baseline(self, baseline: QualitySignalBaseline) -> QualitySignalBaseline:
        """Create or update quality signal baseline for an asset."""
        pass
    
    @abstractmethod
    async def get_baseline(self, asset_id: str) -> QualitySignalBaseline | None:
        """Get quality signal baseline for an asset."""
        pass
    
    @abstractmethod
    async def record_observation(self, observation: QualitySignalObservation) -> QualitySignalObservation:
        """Record a quality signal observation."""
        pass
    
    @abstractmethod
    async def get_observations(
        self, 
        asset_id: str, 
        limit: int = 100
    ) -> list[QualitySignalObservation]:
        """Get recent observations for an asset."""
        pass
    
    # ========== Incident Management ==========
    
    @abstractmethod
    async def inject_incident(self, request: InjectIncidentRequest) -> ActiveIncident:
        """Inject a simulated incident."""
        pass
    
    @abstractmethod
    async def get_incident(self, incident_id: str) -> ActiveIncident | None:
        """Get incident by ID."""
        pass
    
    @abstractmethod
    async def list_active_incidents(self) -> list[ActiveIncident]:
        """List all active (unresolved) incidents."""
        pass
    
    @abstractmethod
    async def resolve_incident(self, incident_id: str) -> ActiveIncident | None:
        """Mark an incident as resolved."""
        pass
    
    @abstractmethod
    async def store_diagnosis(self, diagnosis: DiagnosisResponse) -> DiagnosisResponse:
        """Store a diagnosis result (for future retrieval/audit)."""
        pass
    
    # ========== Governance: Findings & Reviews ==========
    
    @abstractmethod
    async def create_finding(self, finding: SuggestedFinding) -> SuggestedFinding:
        """Create a new governance finding (always starts as 'pending')."""
        pass
    
    @abstractmethod
    async def get_finding(self, finding_id: str) -> SuggestedFinding | None:
        """Get a governance finding by ID."""
        pass
    
    @abstractmethod
    async def list_findings(
        self, 
        asset_id: str | None = None,
        status: str | None = None
    ) -> list[SuggestedFinding]:
        """List governance findings, optionally filtered by asset or status."""
        pass
    
    @abstractmethod
    async def review_finding(
        self, 
        finding_id: str, 
        review: GovernanceReviewRequest
    ) -> GovernanceReviewRecord | None:
        """Record human review decision for a finding."""
        pass
    
    @abstractmethod
    async def add_audit_log_entry(self, entry: AuditLogEntry) -> AuditLogEntry:
        """Add an entry to the governance audit log."""
        pass
    
    @abstractmethod
    async def get_audit_log(
        self,
        asset_id: str | None = None,
        action: str | None = None,
        actor: str | None = None,
        finding_id: str | None = None,
        limit: int = 100
    ) -> list[AuditLogEntry]:
        """
        Get governance audit log entries with optional filters.
        
        Args:
            asset_id: Filter by asset ID (exact match)
            action: Filter by action type (exact match, e.g., 'incident_injected', 'finding_created')
            actor: Filter by actor name (case-insensitive substring match)
            finding_id: Filter by finding ID (exact match)
            limit: Maximum entries to return (default 100)
        
        Returns:
            List of audit log entries ordered newest-first
        """
        pass
    
    # ========== Extended Lineage & Diagnosis ==========
    
    @abstractmethod
    async def get_full_lineage_graph(self) -> LineageGraphResponse:
        """Get complete lineage graph for entire data estate."""
        pass
    
    @abstractmethod
    async def get_diagnosis(self, incident_id: str) -> DiagnosisResponse | None:
        """Get stored diagnosis result by incident ID."""
        pass
    
    # ========== Admin Operations ==========
    
    @abstractmethod
    async def reset_all_state(self) -> None:
        """Reset all data (for development/testing only)."""
        pass
