"""Lineage API routes for data dependency tracking."""
from fastapi import APIRouter, Depends, HTTPException, Query
from app.repositories.base import BaseRepository
from app.dependencies import get_repository
from app.schemas.lineage import LineageGraphResponse


router = APIRouter(prefix="/lineage", tags=["Lineage"])


@router.get("", response_model=LineageGraphResponse)
async def get_full_estate_lineage(
    repo: BaseRepository = Depends(get_repository),
):
    """
    Get complete lineage graph for the entire data estate.
    
    Returns all nodes and edges with root_asset_id="" indicating full estate view.
    """
    return await repo.get_full_lineage_graph()


@router.get("/{asset_id}", response_model=LineageGraphResponse)
async def get_asset_lineage(
    asset_id: str,
    depth_upstream: int = Query(2, ge=0, le=10, description="Number of upstream hops to traverse"),
    depth_downstream: int = Query(2, ge=0, le=10, description="Number of downstream hops to traverse"),
    repo: BaseRepository = Depends(get_repository),
):
    """
    Get lineage graph for a specific asset with configurable depth.
    
    Uses BFS traversal to explore upstream and downstream dependencies up to specified depths.
    """
    lineage = await repo.get_lineage_graph(asset_id, depth_upstream, depth_downstream)
    if not lineage:
        raise HTTPException(status_code=404, detail=f"Asset '{asset_id}' not found")
    return lineage
