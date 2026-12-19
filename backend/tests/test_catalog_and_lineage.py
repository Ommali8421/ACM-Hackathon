"""Tests for catalog (asset discovery) and lineage (data dependency) APIs."""
import pytest


def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["storage_backend"] == "memory"


def test_list_all_assets(client):
    """Test listing all assets returns 5 synthetic estate assets."""
    response = client.get("/api/v1/assets")
    assert response.status_code == 200
    assets = response.json()
    assert len(assets) == 5
    
    asset_ids = {a["asset_id"] for a in assets}
    expected_ids = {"raw_orders_db", "stg_order_events", "fact_daily_revenue", 
                   "exec_finance_dashboard", "ml_churn_features"}
    assert asset_ids == expected_ids


def test_search_assets_by_query(client):
    """Test asset search with substring query."""
    response = client.get("/api/v1/assets?q=revenue")
    assert response.status_code == 200
    assets = response.json()
    assert len(assets) >= 1
    
    # Verify all results contain 'revenue' in name, description, tags, or business terms
    for asset in assets:
        assert "revenue" in asset["display_name"].lower() or \
               (asset["description"] and "revenue" in asset["description"].lower()) or \
               any("revenue" in tag.lower() for tag in asset["tags"])


def test_filter_assets_by_type(client):
    """Test filtering assets by asset_type."""
    response = client.get("/api/v1/assets?asset_type=table")
    assert response.status_code == 200
    assets = response.json()
    assert all(a["asset_type"] == "table" for a in assets)
    assert len(assets) == 3  # raw_orders_db, stg_order_events, fact_daily_revenue


def test_filter_assets_by_owner(client):
    """Test filtering assets by owner substring."""
    response = client.get("/api/v1/assets?owner=Team")
    assert response.status_code == 200
    assets = response.json()
    assert all("Team" in a["owner"] for a in assets if a["owner"])


def test_filter_assets_by_tag(client):
    """Test filtering assets by tag."""
    response = client.get("/api/v1/assets?tag=critical")
    assert response.status_code == 200
    assets = response.json()
    assert all("critical" in a["tags"] for a in assets)


def test_get_asset_detail(client):
    """Test retrieving detailed asset information."""
    response = client.get("/api/v1/assets/exec_finance_dashboard")
    assert response.status_code == 200
    asset = response.json()
    
    assert asset["asset_id"] == "exec_finance_dashboard"
    assert asset["display_name"] == "Executive Finance Dashboard"
    assert asset["asset_type"] == "dashboard"
    assert "VP Finance" in asset["owner"]
    assert len(asset["tags"]) > 0
    assert len(asset["business_terms"]) > 0
    assert len(asset["governance_rules"]) > 0


def test_get_asset_signals(client):
    """Test retrieving quality signals (baseline + observations) for an asset."""
    response = client.get("/api/v1/assets/fact_daily_revenue/signals")
    assert response.status_code == 200
    signals = response.json()
    
    assert signals["asset_id"] == "fact_daily_revenue"
    assert signals["baseline"] is not None
    assert isinstance(signals["recent_observations"], list)
    assert len(signals["recent_observations"]) >= 2


def test_get_asset_404(client):
    """Test 404 on nonexistent asset."""
    response = client.get("/api/v1/assets/nonexistent_asset")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_full_lineage_graph(client):
    """Test retrieving complete estate lineage graph."""
    response = client.get("/api/v1/lineage")
    assert response.status_code == 200
    lineage = response.json()
    
    assert lineage["root_asset_id"] == ""  # Empty string indicates full estate
    assert len(lineage["nodes"]) == 5
    assert len(lineage["edges"]) == 4
    
    # Verify edges connect known assets
    edge_pairs = {(e["from_asset_id"], e["to_asset_id"]) for e in lineage["edges"]}
    assert ("raw_orders_db", "stg_order_events") in edge_pairs
    assert ("stg_order_events", "fact_daily_revenue") in edge_pairs


def test_get_asset_lineage_subgraph(client):
    """Test retrieving lineage subgraph with depth limits."""
    response = client.get("/api/v1/lineage/fact_daily_revenue?depth_upstream=2&depth_downstream=2")
    assert response.status_code == 200
    lineage = response.json()
    
    assert lineage["root_asset_id"] == "fact_daily_revenue"
    assert lineage["depth_upstream"] == 2
    assert lineage["depth_downstream"] == 2
    
    # Should include upstream (stg_order_events, raw_orders_db) and downstream (exec_finance_dashboard, ml_churn_features)
    node_ids = {n["asset_id"] for n in lineage["nodes"]}
    assert "fact_daily_revenue" in node_ids
    assert "raw_orders_db" in node_ids  # 2 hops upstream
    assert "exec_finance_dashboard" in node_ids  # 1 hop downstream


def test_get_lineage_404(client):
    """Test 404 on lineage for nonexistent asset."""
    response = client.get("/api/v1/lineage/nonexistent_asset")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
