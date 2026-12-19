"""Trust assessment API routes with purpose-aware scoring."""
from fastapi import APIRouter, Depends, HTTPException, Query
from app.repositories.base import BaseRepository
from app.dependencies import get_repository
from app.schemas.trust import IntendedUse, TrustAssessmentResponse
from app.ml import engine


router = APIRouter(prefix="/trust", tags=["Trust Assessment"])


async def _compute_trust_for_asset(
    asset_id: str,
    intended_use: IntendedUse,
    repo: BaseRepository
) -> TrustAssessmentResponse:
    """Helper to compute trust assessment for a single intended use."""
    # Get asset
    asset = await repo.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail=f"Asset '{asset_id}' not found")
    
    # Get baseline and observations
    baseline = await repo.get_baseline(asset_id)
    observations = await repo.get_observations(asset_id, limit=10)
    
    # Calculate governance compliance score from rules
    if asset.governance_rules:
        compliant_count = sum(1 for rule in asset.governance_rules if rule.is_compliant)
        governance_compliance_score = compliant_count / len(asset.governance_rules)
    else:
        governance_compliance_score = 1.0  # Default if no rules (fully compliant)
    
    # Apply findings penalty (clamped between 0.0 and 1.0)
    all_findings = await repo.list_findings(asset_id=asset_id)
    
    for finding in all_findings:
        if finding.status.value == "pending":
            governance_compliance_score -= 0.20
        elif finding.status.value == "needs_review":
            governance_compliance_score -= 0.10
        # approved and rejected have no penalty (resolved by human review)
    
    # Clamp between 0.0 and 1.0
    governance_compliance_score = max(0.0, min(1.0, governance_compliance_score))
    
    # Count active incidents affecting this asset (direct or upstream)
    active_incidents = await repo.list_active_incidents()
    relevant_incidents = []
    
    lineage = await repo.get_full_lineage_graph()
    
    # Build upstream map
    upstream_map: dict[str, list[str]] = {}
    for edge in lineage.edges:
        upstream_map.setdefault(edge.to_asset_id, []).append(edge.from_asset_id)
    
    # Find all upstream assets
    visited = set()
    queue = [asset_id]
    while queue:
        current = queue.pop(0)
        if current in visited:
            continue
        visited.add(current)
        for upstream in upstream_map.get(current, []):
            queue.append(upstream)
    
    # Count incidents affecting this asset or its upstreams
    for incident in active_incidents:
        if incident.target_asset_id in visited:
            relevant_incidents.append(incident)
    
    active_incidents_count = len(relevant_incidents)
    
    # Compute trust assessment
    trust_assessment = engine.evaluate_trust_for_purpose(
        asset_id=asset_id,
        intended_use=intended_use,
        baseline=baseline,
        recent_observations=observations,
        active_incidents_count=active_incidents_count,
        governance_compliance_score=governance_compliance_score,
    )
    
    # Update display_name
    trust_assessment.display_name = asset.display_name
    
    return trust_assessment


@router.get("/{asset_id}", response_model=TrustAssessmentResponse)
async def assess_trust(
    asset_id: str,
    intended_use: IntendedUse = Query(
        IntendedUse.executive_financial_reporting,
        description="Intended use case for trust assessment"
    ),
    repo: BaseRepository = Depends(get_repository),
):
    """
    Assess purpose-aware trust score for an asset.
    
    Trust score is parameterized by intended_use with different dimension weights:
    - executive_financial_reporting: High weight on freshness and governance
    - ml_model_training: High weight on quality and lineage
    - internal_exploratory_analysis: Balanced weights, more tolerant
    """
    return await _compute_trust_for_asset(asset_id, intended_use, repo)


@router.get("/{asset_id}/compare", response_model=list[TrustAssessmentResponse])
async def compare_trust_across_purposes(
    asset_id: str,
    repo: BaseRepository = Depends(get_repository),
):
    """
    Compare trust assessments across all intended use cases.
    
    Returns trust scores for executive_financial_reporting, ml_model_training,
    and internal_exploratory_analysis side-by-side for Trust UI comparison.
    """
    assessments = []
    
    for intended_use in IntendedUse:
        assessment = await _compute_trust_for_asset(asset_id, intended_use, repo)
        assessments.append(assessment)
    
    return assessments
