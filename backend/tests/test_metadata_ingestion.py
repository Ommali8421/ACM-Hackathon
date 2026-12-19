"""Tests for automated metadata ingestion endpoint."""
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="function")
def client():
    """Create a test client with clean state before each test."""
    with TestClient(app) as test_client:
        # Reset state before each test
        test_client.post("/api/v1/incidents/reset")
        yield test_client


def test_ingest_new_asset_basic(client):
    """Test ingesting a new asset with minimal data."""
    payload = {
        "asset": {
            "asset_id": "test.new_asset",
            "asset_type": "table",
            "display_name": "Test New Asset",
            "description": "Test asset for ingestion",
            "owner": "Test Team",
            "tags": ["test"],
            "schema_columns": [],
            "business_terms": [],
            "governance_rules": [],
            "sensitivity_level": "internal",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "upstream_edges": [],
        "baseline": None
    }
    
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert result["asset_id"] == "test.new_asset"
    assert result["status"] == "created"
    assert result["edges_added"] == 0
    assert result["baseline_saved"] is False
    assert len(result["auto_generated_finding_ids"]) == 0  # No PII, has owner
    
    # Verify asset exists
    asset_response = client.get("/api/v1/assets/test.new_asset")
    assert asset_response.status_code == 200
    asset = asset_response.json()
    assert asset["display_name"] == "Test New Asset"


def test_ingest_update_existing_asset(client):
    """Test updating an existing asset via ingestion."""
    asset_id = "raw_orders_db"  # From seed data
    
    # Get original asset
    original_response = client.get(f"/api/v1/assets/{asset_id}")
    assert original_response.status_code == 200
    original = original_response.json()
    
    # Update via ingestion
    payload = {
        "asset": {
            **original,
            "description": "UPDATED DESCRIPTION via ingestion",
        },
        "upstream_edges": [],
        "baseline": None
    }
    
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert result["asset_id"] == asset_id
    assert result["status"] == "updated"
    
    # Verify update persisted
    updated_response = client.get(f"/api/v1/assets/{asset_id}")
    updated = updated_response.json()
    assert updated["description"] == "UPDATED DESCRIPTION via ingestion"


def test_ingest_with_upstream_edges(client):
    """Test ingesting asset with upstream lineage edges."""
    payload = {
        "asset": {
            "asset_id": "test.downstream_asset",
            "asset_type": "table",
            "display_name": "Test Downstream Asset",
            "description": "Asset with upstream dependencies",
            "owner": "Test Team",
            "tags": [],
            "schema_columns": [],
            "business_terms": [],
            "governance_rules": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "upstream_edges": [
            {
                "from_asset_id": "raw_orders_db",
                "pipeline_name": "test_pipeline_1",
                "pipeline_schedule": "0 1 * * *",
                "last_run_status": "success",
                "last_run_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "from_asset_id": "stg_order_events",
                "pipeline_name": "test_pipeline_2",
                "pipeline_schedule": "0 2 * * *",
            }
        ],
        "baseline": None
    }
    
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert result["edges_added"] == 2
    
    # Verify lineage edges exist
    lineage_response = client.get("/api/v1/lineage/test.downstream_asset", params={
        "depth_upstream": 1,
        "depth_downstream": 0
    })
    assert lineage_response.status_code == 200
    lineage = lineage_response.json()
    
    # Should have 3 nodes (asset + 2 upstream)
    assert len(lineage["nodes"]) == 3
    assert len(lineage["edges"]) == 2


def test_ingest_with_baseline(client):
    """Test ingesting asset with quality baseline."""
    payload = {
        "asset": {
            "asset_id": "test.asset_with_baseline",
            "asset_type": "table",
            "display_name": "Test Asset With Baseline",
            "owner": "Test Team",
            "tags": [],
            "schema_columns": [],
            "business_terms": [],
            "governance_rules": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "upstream_edges": [],
        "baseline": {
            "expected_refresh_interval_minutes": 60,
            "expected_row_count_min": 1000,
            "expected_row_count_max": 10000,
            "expected_column_count": 5,
            "expected_column_names": ["id", "name", "value", "created_at", "updated_at"],
            "expected_null_rate_max": 0.05,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
    }
    
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert result["baseline_saved"] is True
    
    # Verify baseline persisted
    signals_response = client.get("/api/v1/assets/test.asset_with_baseline/signals")
    assert signals_response.status_code == 200
    signals = signals_response.json()
    
    assert signals["baseline"] is not None
    assert signals["baseline"]["expected_refresh_interval_minutes"] == 60
    assert signals["baseline"]["expected_row_count_min"] == 1000


def test_ingest_pii_classification_finding(client):
    """Test automatic PII classification finding for sensitive columns."""
    payload = {
        "asset": {
            "asset_id": "test.pii_asset",
            "asset_type": "table",
            "display_name": "Test PII Asset",
            "owner": "Test Team",
            "tags": [],
            "schema_columns": [
                {
                    "name": "user_id",
                    "data_type": "INTEGER",
                    "is_nullable": False,
                    "is_primary_key": True
                },
                {
                    "name": "customer_email",
                    "data_type": "VARCHAR(255)",
                    "is_nullable": True,
                    "description": "Customer email address (PII)"
                },
                {
                    "name": "phone_number",
                    "data_type": "VARCHAR(50)",
                    "is_nullable": True
                }
            ],
            "business_terms": [],
            "governance_rules": [],
            "sensitivity_level": "internal",  # NOT restricted
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "upstream_edges": [],
        "baseline": None
    }
    
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert len(result["auto_generated_finding_ids"]) == 1
    
    finding_id = result["auto_generated_finding_ids"][0]
    assert "pii" in finding_id
    
    # Verify finding details
    finding_response = client.get(f"/api/v1/governance/findings/{finding_id}")
    assert finding_response.status_code == 200
    finding = finding_response.json()
    
    assert finding["finding_type"] == "pii_classification"
    assert finding["status"] == "pending"  # Must be pending
    assert finding["asset_id"] == "test.pii_asset"
    assert "email" in finding["description"] or "phone" in finding["description"]


def test_ingest_no_pii_finding_if_restricted(client):
    """Test that PII finding is NOT created if sensitivity is already restricted."""
    payload = {
        "asset": {
            "asset_id": "test.restricted_pii_asset",
            "asset_type": "table",
            "display_name": "Test Restricted PII Asset",
            "owner": "Test Team",
            "tags": [],
            "schema_columns": [
                {
                    "name": "customer_email",
                    "data_type": "VARCHAR(255)",
                    "is_nullable": True
                }
            ],
            "business_terms": [],
            "governance_rules": [],
            "sensitivity_level": "restricted",  # Already restricted
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "upstream_edges": [],
        "baseline": None
    }
    
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    # Should NOT create PII finding
    assert len(result["auto_generated_finding_ids"]) == 0


def test_ingest_ownership_gap_finding(client):
    """Test automatic ownership gap finding for unassigned assets."""
    test_cases = [
        {"owner": None, "should_trigger": True},
        {"owner": "", "should_trigger": True},
        {"owner": "TBD", "should_trigger": True},
        {"owner": "Unassigned", "should_trigger": True},
        {"owner": "  ", "should_trigger": True},  # Whitespace only
        {"owner": "Data Team", "should_trigger": False},
    ]
    
    for i, test_case in enumerate(test_cases):
        payload = {
            "asset": {
                "asset_id": f"test.ownership_test_{i}",
                "asset_type": "table",
                "display_name": f"Test Ownership {i}",
                "owner": test_case["owner"],
                "tags": [],
                "schema_columns": [],
                "business_terms": [],
                "governance_rules": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
            "upstream_edges": [],
            "baseline": None
        }
        
        response = client.post("/api/v1/assets/ingest", json=payload)
        assert response.status_code == 200
        
        result = response.json()
        
        if test_case["should_trigger"]:
            assert len(result["auto_generated_finding_ids"]) == 1
            finding_id = result["auto_generated_finding_ids"][0]
            assert "owner" in finding_id
            
            # Verify finding
            finding_response = client.get(f"/api/v1/governance/findings/{finding_id}")
            finding = finding_response.json()
            assert finding["finding_type"] == "ownership_gap"
            assert finding["status"] == "pending"
        else:
            assert len(result["auto_generated_finding_ids"]) == 0


def test_ingest_audit_log_entry(client):
    """Test that ingestion creates an audit log entry."""
    payload = {
        "asset": {
            "asset_id": "test.audit_test",
            "asset_type": "table",
            "display_name": "Test Audit Asset",
            "owner": "Test Team",
            "tags": [],
            "schema_columns": [],
            "business_terms": [],
            "governance_rules": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "upstream_edges": [],
        "baseline": None
    }
    
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    # Check audit log
    audit_response = client.get("/api/v1/governance/audit-log", params={
        "action": "asset_ingested",
        "asset_id": "test.audit_test"
    })
    assert audit_response.status_code == 200
    entries = audit_response.json()
    
    assert len(entries) == 1
    entry = entries[0]
    assert entry["action"] == "asset_ingested"
    assert entry["actor"] == "Metadata Ingestion API"
    assert entry["asset_id"] == "test.audit_test"
    assert "created" in entry["details"].lower()


def test_ingest_reset_cleans_ingested_assets(client):
    """Test that POST /reset cleans up ingested assets."""
    # Ingest a new asset
    payload = {
        "asset": {
            "asset_id": "test.reset_test",
            "asset_type": "table",
            "display_name": "Test Reset Asset",
            "owner": "Test Team",
            "tags": [],
            "schema_columns": [],
            "business_terms": [],
            "governance_rules": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "upstream_edges": [],
        "baseline": None
    }
    
    ingest_response = client.post("/api/v1/assets/ingest", json=payload)
    assert ingest_response.status_code == 200
    
    # Verify asset exists
    get_response = client.get("/api/v1/assets/test.reset_test")
    assert get_response.status_code == 200
    
    # Reset
    reset_response = client.post("/api/v1/incidents/reset")
    assert reset_response.status_code == 200
    
    # Verify ingested asset is gone (back to seed data only)
    get_after_reset = client.get("/api/v1/assets/test.reset_test")
    assert get_after_reset.status_code == 404


def test_ingest_sample_asset_with_pii_and_ownership_findings(client):
    """Test ingesting marketing_attribution_mart from sample JSON creates 2 pending findings."""
    import json
    from pathlib import Path
    
    sample_file = Path(__file__).parent.parent / "app" / "data" / "sample_ingest_asset.json"
    with open(sample_file, "r", encoding="utf-8") as f:
        payload = json.load(f)
    
    # Ingest the asset
    response = client.post("/api/v1/assets/ingest", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert result["asset_id"] == "analytics.marketing_attribution_mart"
    assert result["status"] == "created"
    assert result["edges_added"] == 1
    assert result["baseline_saved"] is True
    assert len(result["auto_generated_finding_ids"]) == 2  # PII + ownership
    
    # Verify PII finding was created
    pii_finding_id = [fid for fid in result["auto_generated_finding_ids"] if "pii" in fid][0]
    finding_response = client.get(f"/api/v1/governance/findings/{pii_finding_id}")
    assert finding_response.status_code == 200
    pii_finding = finding_response.json()
    assert pii_finding["finding_type"] == "pii_classification"
    assert pii_finding["severity"] == "warning"
    assert pii_finding["status"] == "pending"
    assert "customer_email" in pii_finding["description"] or "customer_phone" in pii_finding["description"]
    
    # Verify ownership finding was created
    owner_finding_id = [fid for fid in result["auto_generated_finding_ids"] if "owner" in fid][0]
    finding_response2 = client.get(f"/api/v1/governance/findings/{owner_finding_id}")
    assert finding_response2.status_code == 200
    owner_finding = finding_response2.json()
    assert owner_finding["finding_type"] == "ownership_gap"
    assert owner_finding["severity"] == "info"
    assert owner_finding["status"] == "pending"
    assert "TBD" in owner_finding["description"]
    
    # Verify lineage graph includes the new edge
    lineage_response = client.get("/api/v1/lineage/analytics.marketing_attribution_mart", params={
        "depth_upstream": 2,
        "depth_downstream": 0
    })
    assert lineage_response.status_code == 200
    lineage = lineage_response.json()
    
    # Should have 3 nodes: marketing_attribution_mart + fact_daily_revenue + stg_order_events (2-hop upstream)
    assert len(lineage["nodes"]) == 3
    node_ids = {n["asset_id"] for n in lineage["nodes"]}
    assert "analytics.marketing_attribution_mart" in node_ids
    assert "fact_daily_revenue" in node_ids
    assert "stg_order_events" in node_ids
    
    # Should have 2 edges: stg_order_events -> fact_daily_revenue -> marketing_attribution_mart
    assert len(lineage["edges"]) == 2
    
    # Verify direct edge exists: fact_daily_revenue -> marketing_attribution_mart
    edge_pairs = {(e["from_asset_id"], e["to_asset_id"]) for e in lineage["edges"]}
    assert ("fact_daily_revenue", "analytics.marketing_attribution_mart") in edge_pairs
    
    # Verify baseline via signals endpoint
    signals_response = client.get("/api/v1/assets/analytics.marketing_attribution_mart/signals")
    assert signals_response.status_code == 200
    signals = signals_response.json()
    
    baseline = signals["baseline"]
    assert baseline is not None
    assert baseline["asset_id"] == "analytics.marketing_attribution_mart"
    assert baseline["expected_refresh_interval_minutes"] == 1440
    assert baseline["expected_row_count_min"] == 50
    assert baseline["expected_row_count_max"] == 5000
    assert baseline["expected_column_count"] == 7
    assert len(baseline["expected_column_names"]) == 7

