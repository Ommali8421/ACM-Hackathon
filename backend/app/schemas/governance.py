"""Governance and human-in-the-loop review schemas."""
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator


class FindingStatus(str, Enum):
    """Status of a governance finding requiring human review."""
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    needs_review = "needs_review"


class SuggestedFinding(BaseModel):
    """AI-suggested governance finding requiring human review."""
    model_config = ConfigDict(from_attributes=True)
    
    finding_id: str = Field(..., description="Unique finding identifier")
    asset_id: str = Field(..., description="Asset this finding relates to")
    
    finding_type: str = Field(..., description="Type of finding: quality_alert, ownership_gap, pii_classification, semantic_tag")
    severity: str = Field(..., description="Finding severity: info, warning, critical")
    
    title: str = Field(..., description="Short finding title")
    description: str = Field(..., description="Detailed finding description")
    suggested_action: str = Field(..., description="AI-suggested remediation action")
    
    # Human-in-the-Loop (REQUIRED per backend-rules.md)
    status: FindingStatus = Field(default=FindingStatus.pending, description="Always starts as 'pending', requires human review")
    
    detected_at: datetime = Field(..., description="Finding detection timestamp (UTC)")
    reviewed_at: datetime | None = Field(None, description="Human review timestamp (UTC)")
    reviewed_by: str | None = Field(None, description="Reviewer name")
    review_note: str | None = Field(None, description="Reviewer's decision note")


class GovernanceReviewRequest(BaseModel):
    """Request to review a governance finding (human decision)."""
    model_config = ConfigDict(from_attributes=True)
    
    decision: FindingStatus = Field(..., description="Review decision: approved, rejected, needs_review")
    reviewer_name: str = Field(..., min_length=1, description="Name of the reviewer (must be non-empty)")
    note: str = Field(..., min_length=1, description="Explanation for the decision (must be non-empty)")
    
    @field_validator('decision')
    @classmethod
    def validate_decision(cls, v: FindingStatus) -> FindingStatus:
        """Ensure decision is not 'pending' (must be an actual decision)."""
        if v == FindingStatus.pending:
            raise ValueError("Decision cannot be 'pending' — must be approved, rejected, or needs_review")
        return v


class GovernanceReviewRecord(BaseModel):
    """Complete governance review record after human decision."""
    model_config = ConfigDict(from_attributes=True)
    
    finding_id: str = Field(..., description="Finding identifier")
    asset_id: str = Field(..., description="Related asset identifier")
    
    finding_type: str = Field(..., description="Type of finding")
    title: str = Field(..., description="Finding title")
    
    # Review details
    status: FindingStatus = Field(..., description="Current status after review")
    reviewed_at: datetime = Field(..., description="Review timestamp (UTC)")
    reviewed_by: str = Field(..., description="Reviewer name")
    review_note: str = Field(..., description="Reviewer's decision note")


class AuditLogEntry(BaseModel):
    """Governance audit log entry for compliance tracking."""
    model_config = ConfigDict(from_attributes=True)
    
    entry_id: str = Field(..., description="Unique audit log entry identifier")
    
    action: str = Field(..., description="Action taken: finding_created, finding_reviewed, rule_updated")
    actor: str = Field(..., description="Who performed the action")
    
    asset_id: str | None = Field(None, description="Related asset identifier (if applicable)")
    finding_id: str | None = Field(None, description="Related finding identifier (if applicable)")
    
    details: str = Field(..., description="Human-readable description of the action")
    
    timestamp: datetime = Field(..., description="Action timestamp (UTC)")
