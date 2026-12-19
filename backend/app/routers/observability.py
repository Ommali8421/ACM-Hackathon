"""Observability API routes for anomaly detection."""
from fastapi import APIRouter, Depends, Query
from app.repositories.base import BaseRepository
from app.dependencies import get_repository
from app.schemas.observability import AnomalyResult
from app.ml import engine


router = APIRouter(prefix="/observability", tags=["Observability"])


@router.get("/anomalies", response_model=list[AnomalyResult])
async def detect_all_anomalies(
    asset_id: str | None = Query(None, description="Filter by specific asset ID"),
    anomalous_only: bool = Query(False, description="Return only anomalous signals"),
    repo: BaseRepository = Depends(get_repository),
):
    """
    Detect anomalies across all assets (or specific asset if filtered).
    
    Runs anomaly detection by comparing recent observations against baselines.
    """
    all_anomalies = []
    
    # Get all assets or specific asset
    if asset_id:
        asset = await repo.get_asset(asset_id)
        if not asset:
            return []
        asset_ids = [asset_id]
    else:
        assets = await repo.list_assets()
        asset_ids = [a.asset_id for a in assets]
    
    # Detect anomalies for each asset
    for aid in asset_ids:
        baseline = await repo.get_baseline(aid)
        observations = await repo.get_observations(aid, limit=10)
        
        if baseline and observations:
            anomalies = engine.detect_anomalies(aid, baseline, observations)
            all_anomalies.extend(anomalies)
    
    # Filter to only anomalous if requested
    if anomalous_only:
        all_anomalies = [a for a in all_anomalies if a.is_anomalous]
    
    return all_anomalies
