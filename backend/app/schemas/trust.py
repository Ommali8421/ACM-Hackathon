"""Purpose-aware data trust assessment schemas."""
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class IntendedUse(str, Enum):
    """Intended use case for trust assessment."""
    executive_financial_reporting = "executive_financial_reporting"
    ml_model_training = "ml_model_training"
    internal_exploratory_analysis = "internal_exploratory_analysis"


class TrustDimensionScore(BaseModel):
    """Individual dimension contributing to trust score."""
    model_config = ConfigDict(from_attributes=True)
    
    freshness: float = Field(..., ge=0.0, le=1.0, description="Freshness dimension score (0.0 to 1.0)")
    quality: float = Field(..., ge=0.0, le=1.0, description="Quality dimension score (0.0 to 1.0)")
    lineage_provenance: float = Field(..., ge=0.0, le=1.0, description="Lineage/provenance dimension score (0.0 to 1.0)")
    governance_status: float = Field(..., ge=0.0, le=1.0, description="Governance compliance dimension score (0.0 to 1.0)")


class TrustAssessmentResponse(BaseModel):
    """Complete trust assessment response with dimension breakdown."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Asset being assessed")
    display_name: str = Field(..., description="Human-readable asset name")
    
    intended_use: IntendedUse = Field(..., description="Intended use case parameterizing the assessment")
    
    trust_score: float = Field(..., ge=0.0, le=1.0, description="Overall trust score (0.0 to 1.0)")
    dimensions: TrustDimensionScore = Field(..., description="Breakdown of contributing dimension scores")
    
    # Incident impact explanation
    active_incidents_count: int = Field(default=0, description="Number of active incidents affecting this asset")
    explanation: str = Field(..., description="Human-readable explanation of trust score, including how incidents affect it")
    
    # Optional: before/after incident comparison
    trust_score_before_incidents: float | None = Field(None, ge=0.0, le=1.0, description="Trust score if incidents were resolved")
