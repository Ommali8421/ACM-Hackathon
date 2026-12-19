"""Lineage graph schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class LineageNode(BaseModel):
    """Node in the lineage graph representing a data asset."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Unique asset identifier")
    display_name: str = Field(..., description="Human-readable display name")
    asset_type: str = Field(..., description="Asset type: table, view, file, stream")
    owner: Optional[str] = Field(None, description="Asset owner or team")


class LineageEdge(BaseModel):
    """Edge in the lineage graph representing a dependency."""
    model_config = ConfigDict(from_attributes=True)
    
    from_asset_id: str = Field(..., description="Source asset identifier (upstream)")
    to_asset_id: str = Field(..., description="Target asset identifier (downstream)")
    
    # Pipeline metadata
    pipeline_name: Optional[str] = Field(None, description="ETL/pipeline job name creating this dependency")
    pipeline_schedule: Optional[str] = Field(None, description="Pipeline schedule (e.g., '0 2 * * *' for daily at 2am)")
    
    # Execution status
    last_run_status: Optional[str] = Field(None, description="Last pipeline run status: success, failed, running")
    last_run_at: Optional[datetime] = Field(None, description="Last pipeline run timestamp (UTC)")


class LineageGraphResponse(BaseModel):
    """Complete lineage graph for a given asset."""
    model_config = ConfigDict(from_attributes=True)
    
    root_asset_id: str = Field(..., description="Asset ID for which lineage was requested")
    nodes: list[LineageNode] = Field(..., description="All nodes in the lineage graph")
    edges: list[LineageEdge] = Field(..., description="All edges (dependencies) in the lineage graph")
    depth_upstream: int = Field(default=0, description="Number of upstream hops traversed")
    depth_downstream: int = Field(default=0, description="Number of downstream hops traversed")
