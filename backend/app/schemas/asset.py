"""Data asset schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ColumnSchema(BaseModel):
    """Column metadata within a data asset."""
    model_config = ConfigDict(from_attributes=True)
    
    name: str = Field(..., description="Column name")
    data_type: str = Field(..., description="Data type (e.g., VARCHAR, INTEGER, TIMESTAMP)")
    is_nullable: bool = Field(default=True, description="Whether column allows NULL values")
    is_primary_key: bool = Field(default=False, description="Whether column is part of primary key")
    description: Optional[str] = Field(None, description="Column description")


class BusinessTerm(BaseModel):
    """Business glossary term linked to an asset."""
    model_config = ConfigDict(from_attributes=True)
    
    term: str = Field(..., description="Business term name")
    definition: str = Field(..., description="Term definition")
    steward: Optional[str] = Field(None, description="Data steward responsible for this term")


class GovernanceRule(BaseModel):
    """Governance policy rule applied to an asset."""
    model_config = ConfigDict(from_attributes=True)
    
    rule_id: str = Field(..., description="Unique rule identifier")
    rule_type: str = Field(..., description="Type of rule (e.g., retention, encryption, masking)")
    description: str = Field(..., description="Rule description")
    is_compliant: bool = Field(default=True, description="Current compliance status")


class AssetSummary(BaseModel):
    """Lightweight data asset summary for list views."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Unique asset identifier (e.g., warehouse.orders)")
    asset_type: str = Field(..., description="Asset type: table, view, file, stream")
    display_name: str = Field(..., description="Human-readable display name")
    description: Optional[str] = Field(None, description="Asset description")
    owner: Optional[str] = Field(None, description="Asset owner or team")
    tags: list[str] = Field(default_factory=list, description="Classification tags")
    created_at: datetime = Field(..., description="Asset creation timestamp (UTC)")
    updated_at: datetime = Field(..., description="Last metadata update timestamp (UTC)")


class AssetDetail(BaseModel):
    """Complete data asset details including schema and governance."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Unique asset identifier")
    asset_type: str = Field(..., description="Asset type: table, view, file, stream")
    display_name: str = Field(..., description="Human-readable display name")
    description: Optional[str] = Field(None, description="Asset description")
    owner: Optional[str] = Field(None, description="Asset owner or team")
    tags: list[str] = Field(default_factory=list, description="Classification tags")
    
    # Schema details
    schema_columns: list[ColumnSchema] = Field(default_factory=list, description="Column schemas")
    
    # Business metadata
    business_terms: list[BusinessTerm] = Field(default_factory=list, description="Linked business terms")
    
    # Governance
    governance_rules: list[GovernanceRule] = Field(default_factory=list, description="Applied governance rules")
    sensitivity_level: Optional[str] = Field(None, description="Data sensitivity: public, internal, confidential, restricted")
    
    # Timestamps
    created_at: datetime = Field(..., description="Asset creation timestamp (UTC)")
    updated_at: datetime = Field(..., description="Last metadata update timestamp (UTC)")
    last_accessed_at: Optional[datetime] = Field(None, description="Last access timestamp (UTC)")


class DataAsset(AssetDetail):
    """Alias for AssetDetail to maintain consistency across codebase."""
    pass


class MetadataIngestRequest(BaseModel):
    """Request to ingest a data asset with optional lineage and baseline."""
    model_config = ConfigDict(from_attributes=True)
    
    asset: AssetDetail = Field(..., description="Asset to ingest (create or update)")
    upstream_edges: list[dict] = Field(
        default_factory=list,
        description="Upstream lineage edges (from_asset_id, pipeline_name, etc.)"
    )
    baseline: dict | None = Field(
        None,
        description="Quality signal baseline (optional)"
    )


class MetadataIngestResponse(BaseModel):
    """Response after ingesting metadata."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Ingested asset ID")
    status: str = Field(..., description="Ingestion status: 'created' or 'updated'")
    edges_added: int = Field(default=0, description="Number of lineage edges added")
    baseline_saved: bool = Field(default=False, description="Whether baseline was saved")
    auto_generated_finding_ids: list[str] = Field(
        default_factory=list,
        description="Auto-generated pending finding IDs (PII, ownership gaps, etc.)"
    )
