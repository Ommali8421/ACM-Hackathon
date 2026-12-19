"""Governance and human-in-the-loop review API routes."""
from fastapi import APIRouter, Depends, HTTPException, Query
from app.repositories.base import BaseRepository
from app.dependencies import get_repository
from app.schemas.governance import (
    SuggestedFinding,
    FindingStatus,
    GovernanceReviewRequest,
    GovernanceReviewRecord,
    AuditLogEntry,
)


router = APIRouter(prefix="/governance", tags=["Governance & Audit"])


@router.get("/findings", response_model=list[SuggestedFinding])
async def list_findings(
    asset_id: str | None = Query(None, description="Filter by asset ID"),
    status: FindingStatus | None = Query(None, description="Filter by finding status"),
    finding_type: str | None = Query(None, description="Filter by finding type"),
    repo: BaseRepository = Depends(get_repository),
):
    """
    List governance findings with optional filters.
    
    Returns all findings matching the filter criteria.
    """
    # Get findings with asset_id and status filters
    findings = await repo.list_findings(
        asset_id=asset_id,
        status=status.value if status else None,
    )
    
    # Apply finding_type filter if provided
    if finding_type:
        findings = [f for f in findings if f.finding_type == finding_type]
    
    return findings


@router.get("/findings/{finding_id}", response_model=SuggestedFinding)
async def get_finding(
    finding_id: str,
    repo: BaseRepository = Depends(get_repository),
):
    """Get a specific governance finding by ID."""
    finding = await repo.get_finding(finding_id)
    if not finding:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found")
    return finding


@router.post("/findings/{finding_id}/review", response_model=GovernanceReviewRecord)
async def review_finding(
    finding_id: str,
    review: GovernanceReviewRequest,
    repo: BaseRepository = Depends(get_repository),
):
    """
    Submit human review decision for a governance finding.
    
    Validates:
    - Decision cannot be 'pending' (must be approved, rejected, or needs_review)
    - Reviewer name must be non-empty (min_length=1)
    - Review note must be non-empty (min_length=1)
    
    Returns:
        GovernanceReviewRecord with updated status and review metadata
    """
    # Validate decision is not pending
    if review.decision == FindingStatus.pending:
        raise HTTPException(
            status_code=422,
            detail="Decision cannot be 'pending' — must be approved, rejected, or needs_review"
        )
    
    # Validate reviewer_name and note are not whitespace-only
    if not review.reviewer_name.strip():
        raise HTTPException(
            status_code=422,
            detail="Reviewer name cannot be empty or whitespace-only"
        )
    
    if not review.note.strip():
        raise HTTPException(
            status_code=422,
            detail="Review note cannot be empty or whitespace-only"
        )
    
    # Submit review
    review_record = await repo.review_finding(finding_id, review)
    
    if not review_record:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found")
    
    return review_record


@router.get("/audit-log", response_model=list[AuditLogEntry])
async def get_audit_log(
    asset_id: str | None = Query(None, description="Filter by asset ID"),
    action: str | None = Query(None, description="Filter by action type (exact match)"),
    actor: str | None = Query(None, description="Filter by actor name (case-insensitive substring)"),
    finding_id: str | None = Query(None, description="Filter by finding ID"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum entries to return"),
    repo: BaseRepository = Depends(get_repository),
):
    """
    Get governance audit log entries with rich filtering.
    
    Returns entries ordered newest-first (by timestamp descending).
    
    Example actions: 'incident_injected', 'finding_created', 'finding_reviewed', 'asset_ingested'
    """
    return await repo.get_audit_log(
        asset_id=asset_id,
        action=action,
        actor=actor,
        finding_id=finding_id,
        limit=limit,
    )
