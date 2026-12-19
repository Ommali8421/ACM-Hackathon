"""Observability and anomaly detection schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class QualitySignalBaseline(BaseModel):
    """Baseline quality signal metrics for an asset."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Unique asset identifier")
    
    # Freshness metrics
    expected_refresh_interval_minutes: Optional[int] = Field(None, description="Expected refresh interval in minutes (e.g., 60 for hourly)")
    
    # Volume metrics
    expected_row_count_min: Optional[int] = Field(None, description="Minimum expected row count")
    expected_row_count_max: Optional[int] = Field(None, description="Maximum expected row count")
    
    # Schema metrics
    expected_column_count: Optional[int] = Field(None, description="Expected number of columns")
    expected_column_names: list[str] = Field(default_factory=list, description="Expected column names")
    
    # Quality metrics
    expected_null_rate_max: Optional[float] = Field(None, description="Maximum acceptable null rate (0.0 to 1.0)")
    
    created_at: datetime = Field(..., description="Baseline creation timestamp (UTC)")
    updated_at: datetime = Field(..., description="Last baseline update timestamp (UTC)")


class QualitySignalObservation(BaseModel):
    """Observed quality signal metrics at a point in time."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Unique asset identifier")
    observed_at: datetime = Field(..., description="Observation timestamp (UTC)")
    
    # Freshness observation
    freshness_lag_minutes: Optional[int] = Field(None, description="Minutes since last data refresh")
    
    # Volume observation
    row_count: Optional[int] = Field(None, description="Observed row count")
    
    # Schema observation
    schema_drift: bool = Field(default=False, description="Whether schema has drifted from expected")
    actual_column_count: Optional[int] = Field(None, description="Actual number of columns")
    actual_column_names: list[str] = Field(default_factory=list, description="Actual column names")
    
    # Quality observation
    null_rate: Optional[float] = Field(None, description="Observed null rate (0.0 to 1.0)")


class AnomalyResult(BaseModel):
    """Anomaly detection result for a specific signal."""
    model_config = ConfigDict(from_attributes=True)
    
    asset_id: str = Field(..., description="Unique asset identifier")
    signal_type: str = Field(..., description="Type of signal: freshness, volume, schema, quality")
    
    is_anomalous: bool = Field(..., description="Whether an anomaly was detected")
    severity: str = Field(..., description="Anomaly severity: info, warning, critical")
    
    expected_value: Optional[str] = Field(None, description="Expected value or range (human-readable)")
    observed_value: Optional[str] = Field(None, description="Observed value (human-readable)")
    
    explanation: str = Field(..., description="Human-readable explanation of the anomaly")
    
    detected_at: datetime = Field(..., description="Anomaly detection timestamp (UTC)")
