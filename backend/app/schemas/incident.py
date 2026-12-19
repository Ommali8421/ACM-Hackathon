"""Incident simulation and diagnosis schemas."""
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class IncidentType(str, Enum):
    """Types of incidents that can be injected."""
    upstream_staleness = "upstream_staleness"
    volume_drop = "volume_drop"
    schema_drift = "schema_drift"


class InjectIncidentRequest(BaseModel):
    """Request to inject a simulated incident."""
    model_config = ConfigDict(from_attributes=True)
    
    incident_type: IncidentType = Field(..., description="Type of incident to inject")
    target_asset_id: str = Field(..., description="Asset where incident originates")
    description: str = Field(..., description="Human-readable incident description")


class ActiveIncident(BaseModel):
    """An active incident in the system."""
    model_config = ConfigDict(from_attributes=True)
    
    incident_id: str = Field(..., description="Unique incident identifier")
    incident_type: IncidentType = Field(..., description="Type of incident")
    target_asset_id: str = Field(..., description="Asset where incident originated")
    description: str = Field(..., description="Incident description")
    
    injected_at: datetime = Field(..., description="Incident injection timestamp (UTC)")
    resolved_at: datetime | None = Field(None, description="Incident resolution timestamp (UTC)")
    
    is_active: bool = Field(default=True, description="Whether incident is currently active")


class RootCauseCandidate(BaseModel):
    """A candidate root cause with evidence and uncertainty."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Asset identified as potential root cause")
    display_name: str = Field(..., description="Human-readable asset name")
    
    plausibility_rank: int = Field(..., description="Rank by plausibility (1 = most plausible)")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence score (0.0 to 1.0)")
    
    # Evidence & Uncertainty (REQUIRED per backend-rules.md)
    evidence: list[str] = Field(..., description="Explicit evidence items supporting this root cause")
    uncertainty_note: str = Field(..., description="Explicit statement that this is plausible, not definitive proof")
    
    reasoning: str = Field(..., description="Human-readable explanation of why this is a candidate")


class ImpactedAsset(BaseModel):
    """An asset impacted by an incident (direct or indirect)."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Impacted asset identifier")
    display_name: str = Field(..., description="Human-readable asset name")
    
    impact_type: str = Field(..., description="Type of impact: direct, indirect_downstream")
    severity: str = Field(..., description="Impact severity: low, medium, high, critical")
    
    explanation: str = Field(..., description="How this asset is impacted")


class DiagnosisResponse(BaseModel):
    """Complete diagnosis response including root causes and impact propagation."""
    model_config = ConfigDict(from_attributes=True)
    
    incident_id: str = Field(..., description="Incident being diagnosed")
    incident_type: IncidentType = Field(..., description="Type of incident")
    target_asset_id: str = Field(..., description="Asset where incident originated")
    
    root_cause_candidates: list[RootCauseCandidate] = Field(..., description="Ranked list of potential root causes with evidence")
    impacted_assets: list[ImpactedAsset] = Field(..., description="Assets impacted by this incident (direct + downstream)")
    
    diagnosed_at: datetime = Field(..., description="Diagnosis timestamp (UTC)")
