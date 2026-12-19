"""Tests for incident injection, diagnosis, and trust assessment APIs."""
import pytest


def test_inject_upstream_staleness_incident(client):
    """Test injecting upstream_staleness incident scenario."""
    response = client.post("/api/v1/incidents/inject", json={
        "incident_type": "upstream_staleness",
        "target_asset_id": "raw_orders_db",
        "description": "CDC pipeline failure causing data staleness"
    })
    
    assert response.status_code == 200
    result = response.json()
    
    # Verify incident created
    assert result["incident"]["incident_type"] == "upstream_staleness"
    assert result["incident"]["target_asset_id"] == "raw_orders_db"
    assert result["incident"]["is_active"] is True
    
    # Verify diagnosis
    diagnosis = result["diagnosis"]
    assert len(diagnosis["root_cause_candidates"]) >= 2
    
    # Verify rank #1
    top_candidate = diagnosis["root_cause_candidates"][0]
    assert top_candidate["plausibility_rank"] == 1
    assert top_candidate["asset_id"] == "raw_orders_db"
    assert len(top_candidate["evidence"]) >= 1
    assert top_candidate["uncertainty_note"]
    assert "plausible" in top_candidate["uncertainty_note"].lower()
    
    # Verify evidence quality (no generic strings)
    for evidence_item in top_candidate["evidence"]:
        assert "Direct target" not in evidence_item
        # Should cite pipeline failures or observed deviations
        assert any(keyword in evidence_item.lower() for keyword in 
                  ["pipeline", "failed", "anomaly", "stale", "minutes", "lag"])
    
    # Verify impacted assets
    assert len(diagnosis["impacted_assets"]) >= 1
    impacted_ids = [ia["asset_id"] for ia in diagnosis["impacted_assets"]]
    assert "exec_finance_dashboard" in impacted_ids
    
    # Verify finding created
    assert result["created_finding_id"]


def test_inject_volume_drop_incident(client):
    """Test injecting volume_drop incident scenario."""
    response = client.post("/api/v1/incidents/inject", json={
        "incident_type": "volume_drop",
        "target_asset_id": "stg_order_events",
        "description": "Sudden 65% row count drop in staging layer"
    })
    
    assert response.status_code == 200
    result = response.json()
    
    assert result["incident"]["incident_type"] == "volume_drop"
    assert result["incident"]["target_asset_id"] == "stg_order_events"
    
    # Verify RCA
    assert len(result["diagnosis"]["root_cause_candidates"]) >= 2
    for candidate in result["diagnosis"]["root_cause_candidates"]:
        assert candidate["evidence"]
        assert candidate["uncertainty_note"]
        assert 0.0 <= candidate["confidence_score"] <= 0.95


def test_inject_schema_drift_incident(client):
    """Test injecting schema_drift incident scenario."""
    response = client.post("/api/v1/incidents/inject", json={
        "incident_type": "schema_drift",
        "target_asset_id": "raw_orders_db",
        "description": "Column renamed causing downstream parsing errors"
    })
    
    assert response.status_code == 200
    result = response.json()
    
    assert result["incident"]["incident_type"] == "schema_drift"
    
    # Verify RCA
    diagnosis = result["diagnosis"]
    assert len(diagnosis["root_cause_candidates"]) >= 2
    assert len(diagnosis["impacted_assets"]) >= 1


def test_anomaly_detection_during_incident(client):
    """Test anomaly detection after incident injection."""
    # Inject incident
    client.post("/api/v1/incidents/inject", json={
        "incident_type": "upstream_staleness",
        "target_asset_id": "raw_orders_db",
        "description": "Test staleness"
    })
    
    # Detect anomalies
    response = client.get("/api/v1/observability/anomalies?anomalous_only=true")
    assert response.status_code == 200
    anomalies = response.json()
    
    assert len(anomalies) >= 1
    
    # Verify anomaly structure
    for anomaly in anomalies:
        assert anomaly["asset_id"]
        assert anomaly["signal_type"] in ["freshness", "volume", "schema", "quality"]
        assert anomaly["is_anomalous"] is True
        assert anomaly["severity"] in ["info", "warning", "critical"]
        assert anomaly["explanation"]


def test_purpose_aware_trust_differentiation(client):
    """Test trust scores differ by intended use during incident."""
    # Inject incident
    client.post("/api/v1/incidents/inject", json={
        "incident_type": "upstream_staleness",
        "target_asset_id": "raw_orders_db",
        "description": "Staleness incident"
    })
    
    # Compare trust across purposes
    response = client.get("/api/v1/trust/exec_finance_dashboard/compare")
    assert response.status_code == 200
    assessments = response.json()
    
    assert len(assessments) == 3
    
    # Extract scores by use case
    scores = {a["intended_use"]: a["trust_score"] for a in assessments}
    
    exec_score = scores["executive_financial_reporting"]
    ml_score = scores["ml_model_training"]
    exploratory_score = scores["internal_exploratory_analysis"]
    
    # Verify differentiation: exec < ML < exploratory during staleness
    assert exec_score < 0.50, f"Executive should be < 0.50, got {exec_score}"
    assert exploratory_score >= 0.65, f"Exploratory should be >= 0.65, got {exploratory_score}"
    assert exec_score < ml_score < exploratory_score, \
        f"Expected exec ({exec_score}) < ML ({ml_score}) < exploratory ({exploratory_score})"
    
    # Verify trust_score_before_incidents exists and is higher
    for assessment in assessments:
        assert assessment["trust_score_before_incidents"] is not None
        assert assessment["trust_score_before_incidents"] > assessment["trust_score"]


def test_list_active_incidents(client):
    """Test listing active incidents."""
    # Initially no active incidents (reset in fixture)
    response = client.get("/api/v1/incidents")
    assert response.status_code == 200
    assert len(response.json()) == 0
    
    # Inject incident
    client.post("/api/v1/incidents/inject", json={
        "incident_type": "upstream_staleness",
        "target_asset_id": "raw_orders_db",
        "description": "Test"
    })
    
    # Verify incident listed
    response = client.get("/api/v1/incidents")
    assert response.status_code == 200
    incidents = response.json()
    assert len(incidents) == 1
    assert incidents[0]["is_active"] is True


def test_get_incident_diagnosis(client):
    """Test retrieving stored diagnosis by incident ID."""
    # Inject incident
    inject_response = client.post("/api/v1/incidents/inject", json={
        "incident_type": "volume_drop",
        "target_asset_id": "stg_order_events",
        "description": "Test"
    })
    incident_id = inject_response.json()["incident"]["incident_id"]
    
    # Retrieve diagnosis
    response = client.get(f"/api/v1/incidents/{incident_id}/diagnosis")
    assert response.status_code == 200
    diagnosis = response.json()
    
    assert diagnosis["incident_id"] == incident_id
    assert len(diagnosis["root_cause_candidates"]) >= 2
    assert len(diagnosis["impacted_assets"]) >= 1


def test_reset_clears_incidents_and_restores_baseline(client):
    """Test that reset clears all incidents and restores healthy baseline."""
    # Inject incident
    client.post("/api/v1/incidents/inject", json={
        "incident_type": "upstream_staleness",
        "target_asset_id": "raw_orders_db",
        "description": "Test"
    })
    
    # Verify incident active
    response = client.get("/api/v1/incidents")
    assert len(response.json()) == 1
    
    # Reset
    response = client.post("/api/v1/incidents/reset")
    assert response.status_code == 200
    reset_result = response.json()
    
    assert reset_result["status"] == "reset_complete"
    assert reset_result["active_incidents"] == 0
    assert reset_result["pending_findings"] == 2  # 2 initial seed findings
    
    # Verify no active incidents
    response = client.get("/api/v1/incidents")
    assert len(response.json()) == 0
    
    # Verify trust restored
    response = client.get("/api/v1/trust/exec_finance_dashboard?intended_use=executive_financial_reporting")
    trust = response.json()
    assert trust["trust_score"] >= 0.85  # Healthy baseline
    assert trust["active_incidents_count"] == 0
