"""Tests for audit log filtering (action, actor, finding_id)."""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="function")
def client():
    """Create a test client with clean state before each test."""
    with TestClient(app) as test_client:
        # Reset state before each test
        test_client.post("/api/v1/incidents/reset")
        yield test_client


def test_audit_log_filter_by_action(client):
    """Test filtering audit log by action type."""
    # Inject an incident (creates 'incident_injected' audit entry)
    inject_response = client.post("/api/v1/incidents/inject", json={
        "incident_type": "upstream_staleness",
        "target_asset_id": "raw_orders_db",
        "description": "Test incident for audit filtering"
    })
    assert inject_response.status_code == 200
    
    # Get audit log filtered by action='incident_injected'
    audit_response = client.get("/api/v1/governance/audit-log", params={
        "action": "incident_injected"
    })
    assert audit_response.status_code == 200
    entries = audit_response.json()
    
    # Should have exactly 1 incident_injected entry
    assert len(entries) == 1
    assert entries[0]["action"] == "incident_injected"
    assert "raw_orders_db" in entries[0]["details"]
    
    # Filter by non-existent action
    empty_response = client.get("/api/v1/governance/audit-log", params={
        "action": "nonexistent_action"
    })
    assert empty_response.status_code == 200
    assert len(empty_response.json()) == 0


def test_audit_log_filter_by_actor(client):
    """Test filtering audit log by actor (case-insensitive substring)."""
    # Initial state has findings created by "AI Governance Agent"
    # Get audit log filtered by actor='governance' (case-insensitive substring)
    audit_response = client.get("/api/v1/governance/audit-log", params={
        "actor": "governance"
    })
    assert audit_response.status_code == 200
    entries = audit_response.json()
    
    # Should match "AI Governance Agent"
    assert len(entries) > 0
    for entry in entries:
        assert "governance" in entry["actor"].lower()
    
    # Test case-insensitive match
    audit_upper = client.get("/api/v1/governance/audit-log", params={
        "actor": "GOVERNANCE"
    })
    assert audit_upper.status_code == 200
    assert len(audit_upper.json()) == len(entries)  # Same results
    
    # Test partial match
    audit_partial = client.get("/api/v1/governance/audit-log", params={
        "actor": "AI"
    })
    assert audit_partial.status_code == 200
    assert len(audit_partial.json()) > 0


def test_audit_log_filter_by_finding_id(client):
    """Test filtering audit log by finding_id."""
    # Get all findings
    findings_response = client.get("/api/v1/governance/findings")
    assert findings_response.status_code == 200
    findings = findings_response.json()
    assert len(findings) > 0
    
    finding_id = findings[0]["finding_id"]
    
    # Get audit log filtered by this finding_id
    audit_response = client.get("/api/v1/governance/audit-log", params={
        "finding_id": finding_id
    })
    assert audit_response.status_code == 200
    entries = audit_response.json()
    
    # Should have at least 1 entry (finding_created)
    assert len(entries) >= 1
    assert all(e["finding_id"] == finding_id for e in entries)
    
    # Review the finding (creates finding_reviewed audit entry)
    review_response = client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "approved",
        "reviewer_name": "Test Reviewer",
        "note": "Approved for audit log test"
    })
    assert review_response.status_code == 200
    
    # Now should have 2 entries for this finding
    audit_after_review = client.get("/api/v1/governance/audit-log", params={
        "finding_id": finding_id
    })
    assert audit_after_review.status_code == 200
    entries_after = audit_after_review.json()
    assert len(entries_after) == 2
    actions = {e["action"] for e in entries_after}
    assert actions == {"finding_created", "finding_reviewed"}


def test_audit_log_combined_filters(client):
    """Test combining multiple audit log filters."""
    # Get all findings
    findings_response = client.get("/api/v1/governance/findings")
    findings = findings_response.json()
    finding_id = findings[0]["finding_id"]
    asset_id = findings[0]["asset_id"]
    
    # Combined filter: asset_id + action
    audit_response = client.get("/api/v1/governance/audit-log", params={
        "asset_id": asset_id,
        "action": "finding_created"
    })
    assert audit_response.status_code == 200
    entries = audit_response.json()
    
    # All entries should match both filters
    assert len(entries) > 0
    for entry in entries:
        assert entry["asset_id"] == asset_id
        assert entry["action"] == "finding_created"
    
    # Combined filter: finding_id + actor
    audit_response2 = client.get("/api/v1/governance/audit-log", params={
        "finding_id": finding_id,
        "actor": "AI"
    })
    assert audit_response2.status_code == 200
    entries2 = audit_response2.json()
    assert len(entries2) >= 1
    for entry in entries2:
        assert entry["finding_id"] == finding_id
        assert "ai" in entry["actor"].lower()


def test_audit_log_limit_parameter(client):
    """Test audit log limit parameter."""
    # Get all entries
    audit_all = client.get("/api/v1/governance/audit-log", params={"limit": 1000})
    all_count = len(audit_all.json())
    
    # Get limited entries
    audit_limited = client.get("/api/v1/governance/audit-log", params={"limit": 2})
    assert audit_limited.status_code == 200
    limited_entries = audit_limited.json()
    assert len(limited_entries) == min(2, all_count)
    
    # Verify newest-first ordering
    if len(limited_entries) >= 2:
        assert limited_entries[0]["timestamp"] >= limited_entries[1]["timestamp"]
