"""Catalog API routes for asset discovery."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from app.repositories.base import BaseRepository
from app.dependencies import get_repository
from app.schemas.asset import AssetSummary, AssetDetail, MetadataIngestRequest, MetadataIngestResponse
from app.schemas.observability import QualitySignalBaseline, QualitySignalObservation
from app.schemas.lineage import LineageEdge
from app.schemas.governance import SuggestedFinding, FindingStatus, AuditLogEntry


router = APIRouter(prefix="/assets", tags=["Catalog"])


@router.get("", response_model=list[AssetSummary])
async def list_assets(
    q: str | None = Query(None, description="Search query (case-insensitive substring match across display_name, description, tags, business_terms)"),
    asset_type: str | None = Query(None, description="Filter by asset type"),
    owner: str | None = Query(None, description="Filter by owner"),
    tag: str | None = Query(None, description="Filter by tag"),
    repo: BaseRepository = Depends(get_repository),
):
    """
    List all data assets with optional filtering and search.
    
    Supports:
    - Full-text search across display_name, description, tags, business_terms (case-insensitive)
    - Filtering by asset_type, owner, tag
    """
    assets = await repo.list_assets()
    
    # Apply filters
    if asset_type:
        assets = [a for a in assets if a.asset_type == asset_type]
    
    if owner:
        assets = [a for a in assets if a.owner and owner.lower() in a.owner.lower()]
    
    if tag:
        assets = [a for a in assets if tag.lower() in [t.lower() for t in a.tags]]
    
    # Apply search query
    if q:
        q_lower = q.lower()
        filtered_assets = []
        for asset in assets:
            # Get full asset details for business term search
            detail = await repo.get_asset(asset.asset_id)
            if not detail:
                continue
            
            # Search across display_name, description, tags, business_terms
            matches = (
                (asset.display_name and q_lower in asset.display_name.lower()) or
                (asset.description and q_lower in asset.description.lower()) or
                any(q_lower in tag.lower() for tag in asset.tags) or
                any(q_lower in term.term.lower() or q_lower in term.definition.lower() 
                    for term in detail.business_terms)
            )
            if matches:
                filtered_assets.append(asset)
        assets = filtered_assets
    
    return assets


@router.get("/{asset_id}", response_model=AssetDetail)
async def get_asset_detail(
    asset_id: str,
    repo: BaseRepository = Depends(get_repository),
):
    """Get detailed asset information including schema, business terms, and governance rules."""
    asset = await repo.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail=f"Asset '{asset_id}' not found")
    return asset


@router.get("/{asset_id}/signals")
async def get_asset_quality_signals(
    asset_id: str,
    repo: BaseRepository = Depends(get_repository),
):
    """
    Get quality signal baseline and recent observations for an asset.
    
    Returns:
        JSON with asset_id, baseline (QualitySignalBaseline), recent_observations (list)
    """
    # Verify asset exists
    asset = await repo.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail=f"Asset '{asset_id}' not found")
    
    # Get baseline and observations
    baseline = await repo.get_baseline(asset_id)
    observations = await repo.get_observations(asset_id, limit=10)
    
    return {
        "asset_id": asset_id,
        "baseline": baseline,
        "recent_observations": observations,
    }


@router.post("/ingest", response_model=MetadataIngestResponse)
async def ingest_metadata(
    request: MetadataIngestRequest,
    repo: BaseRepository = Depends(get_repository),
):
    """
    Ingest a data asset with optional lineage edges and quality baseline.
    
    Automated governance checks (always creates 'pending' findings):
    - PII Classification: If column names contain sensitive indicators (email, phone, ssn, card, password, address)
      and sensitivity is not already 'restricted'
    - Ownership Gap: If owner is blank, 'TBD', or 'Unassigned'
    
    Returns:
        MetadataIngestResponse with status, edges_added, baseline_saved, and auto_generated_finding_ids
    """
    # Check if asset already exists
    existing_asset = await repo.get_asset(request.asset.asset_id)
    status = "updated" if existing_asset else "created"
    
    # Upsert asset
    if existing_asset:
        # Update existing
        request.asset.updated_at = datetime.now(timezone.utc)
        await repo.update_asset(request.asset.asset_id, request.asset)
    else:
        # Create new
        request.asset.created_at = datetime.now(timezone.utc)
        request.asset.updated_at = datetime.now(timezone.utc)
        await repo.create_asset(request.asset)
    
    # Add lineage edges
    edges_added = 0
    for edge_data in request.upstream_edges:
        await repo.add_lineage_edge(
            from_asset_id=edge_data.get("from_asset_id"),
            to_asset_id=request.asset.asset_id,
            pipeline_name=edge_data.get("pipeline_name"),
            pipeline_schedule=edge_data.get("pipeline_schedule"),
            last_run_status=edge_data.get("last_run_status"),
            last_run_at=edge_data.get("last_run_at"),
        )
        edges_added += 1
    
    # Save baseline if provided
    baseline_saved = False
    if request.baseline:
        baseline = QualitySignalBaseline(
            asset_id=request.asset.asset_id,
            **request.baseline
        )
        await repo.create_baseline(baseline)
        baseline_saved = True
    
    # Automated governance checks (MUST stay pending, NEVER auto-approved)
    auto_generated_finding_ids = []
    now = datetime.now(timezone.utc)
    
    # Check 1: PII Classification
    # If any column contains sensitive indicators and sensitivity is not 'restricted'
    sensitive_indicators = ["email", "phone", "ssn", "card", "password", "address"]
    matched_cols = []
    for col in request.asset.schema_columns:
        for indicator in sensitive_indicators:
            if indicator in col.name.lower():
                matched_cols.append(col.name)
                break
    
    if matched_cols and request.asset.sensitivity_level != "restricted":
        finding_id = f"finding_pii_{request.asset.asset_id.replace('.', '_')}_{now.strftime('%Y%m%d%H%M%S')}"
        finding = SuggestedFinding(
            finding_id=finding_id,
            asset_id=request.asset.asset_id,
            finding_type="pii_classification",
            severity="warning",
            title=f"Potential PII detected in {request.asset.display_name}",
            description=f"Detected potential PII columns ({', '.join(matched_cols)}) on asset '{request.asset.asset_id}', while sensitivity_level is '{request.asset.sensitivity_level or 'unset'}' instead of 'restricted'.",
            suggested_action="Review column schemas and update sensitivity_level to 'restricted' if PII is confirmed.",
            status=FindingStatus.pending,
            detected_at=now,
        )
        await repo.create_finding(finding)
        auto_generated_finding_ids.append(finding_id)
    
    # Check 2: Ownership Gap
    if not request.asset.owner or request.asset.owner.strip() in ["", "TBD", "Unassigned"]:
        finding_id = f"finding_owner_{request.asset.asset_id.replace('.', '_')}_{now.strftime('%Y%m%d%H%M%S')}"
        finding = SuggestedFinding(
            finding_id=finding_id,
            asset_id=request.asset.asset_id,
            finding_type="ownership_gap",
            severity="info",
            title=f"No owner assigned to {request.asset.display_name}",
            description=f"Asset owner is '{request.asset.owner or '(blank)'}'. Clear ownership improves accountability and trust.",
            suggested_action="Assign a team or individual owner to this asset.",
            status=FindingStatus.pending,
            detected_at=now,
        )
        await repo.create_finding(finding)
        auto_generated_finding_ids.append(finding_id)
    
    # Add audit log entry
    audit_entry = AuditLogEntry(
        entry_id=f"audit_ingest_{request.asset.asset_id.replace('.', '_')}_{now.strftime('%Y%m%d%H%M%S')}",
        action="asset_ingested",
        actor="Metadata Ingestion API",
        asset_id=request.asset.asset_id,
        finding_id=None,
        details=f"{status.capitalize()} asset '{request.asset.display_name}' with {edges_added} upstream edges, baseline={baseline_saved}, auto-findings={len(auto_generated_finding_ids)}",
        timestamp=now,
    )
    await repo.add_audit_log_entry(audit_entry)
    
    return MetadataIngestResponse(
        asset_id=request.asset.asset_id,
        status=status,
        edges_added=edges_added,
        baseline_saved=baseline_saved,
        auto_generated_finding_ids=auto_generated_finding_ids,
    )
