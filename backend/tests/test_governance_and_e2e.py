"""Tests for governance review, audit trail, and end-to-end feedback loops."""
import pytest


def test_list_findings_by_status(client):
    """Test filtering findings by status."""
    response = client.get("/api/v1/governance/findings?status=pending")
    assert response.status_code == 200
    findings = response.json()
    
    # Should have 2 initial seed findings
    assert len(findings) == 2
    assert all(f["status"] == "pending" for f in findings)


def test_list_findings_by_asset_id(client):
    """Test filtering findings by asset ID."""
    response = client.get("/api/v1/governance/findings?asset_id=raw_orders_db")
    assert response.status_code == 200
    findings = response.json()
    
    assert len(findings) >= 1
    assert all(f["asset_id"] == "raw_orders_db" for f in findings)


def test_list_findings_by_type(client):
    """Test filtering findings by finding_type."""
    response = client.get("/api/v1/governance/findings?finding_type=pii_classification")
    assert response.status_code == 200
    findings = response.json()
    
    assert len(findings) >= 1
    assert all(f["finding_type"] == "pii_classification" for f in findings)


def test_get_finding_by_id(client):
    """Test retrieving specific finding by ID."""
    # List findings first
    list_response = client.get("/api/v1/governance/findings")
    findings = list_response.json()
    finding_id = findings[0]["finding_id"]
    
    # Get specific finding
    response = client.get(f"/api/v1/governance/findings/{finding_id}")
    assert response.status_code == 200
    finding = response.json()
    
    assert finding["finding_id"] == finding_id
    assert finding["status"] == "pending"


def test_get_finding_404(client):
    """Test 404 on nonexistent finding ID."""
    response = client.get("/api/v1/governance/findings/nonexistent_finding")
    assert response.status_code == 404


def test_review_validation_empty_note(client):
    """Test 422 validation on empty/whitespace note."""
    # Get a pending finding
    findings = client.get("/api/v1/governance/findings?status=pending").json()
    finding_id = findings[0]["finding_id"]
    
    # Submit review with whitespace-only note
    response = client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "approved",
        "reviewer_name": "Test Reviewer",
        "note": "   "  # Whitespace only
    })
    
    assert response.status_code == 422
    assert "empty" in response.json()["detail"].lower() or "whitespace" in response.json()["detail"].lower()


def test_review_validation_empty_reviewer(client):
    """Test 422 validation on empty reviewer_name."""
    findings = client.get("/api/v1/governance/findings?status=pending").json()
    finding_id = findings[0]["finding_id"]
    
    response = client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "approved",
        "reviewer_name": "  ",  # Whitespace only
        "note": "Valid note"
    })
    
    assert response.status_code == 422


def test_review_validation_pending_decision(client):
    """Test 422 validation on decision='pending'."""
    findings = client.get("/api/v1/governance/findings?status=pending").json()
    finding_id = findings[0]["finding_id"]
    
    response = client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "pending",
        "reviewer_name": "Test Reviewer",
        "note": "Should be rejected"
    })
    
    assert response.status_code == 422
    # The error detail might be a string or dict
    detail = response.json().get("detail", "")
    if isinstance(detail, list):
        detail = str(detail)
    assert "pending" in str(detail).lower()


def test_review_persistence_approved(client):
    """Test human review persistence with approved decision."""
    findings = client.get("/api/v1/governance/findings?status=pending").json()
    finding_id = findings[0]["finding_id"]
    
    response = client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "approved",
        "reviewer_name": "Alice Chen (Data Governance Lead)",
        "note": "PII classification confirmed. Masking policy applied."
    })
    
    assert response.status_code == 200
    review_record = response.json()
    
    assert review_record["status"] == "approved"
    assert review_record["reviewed_by"] == "Alice Chen (Data Governance Lead)"
    assert "masking policy" in review_record["review_note"].lower()
    
    # Verify persistence
    get_response = client.get(f"/api/v1/governance/findings/{finding_id}")
    finding = get_response.json()
    assert finding["status"] == "approved"
    assert finding["reviewed_by"] == "Alice Chen (Data Governance Lead)"


def test_review_persistence_rejected(client):
    """Test human review persistence with rejected decision."""
    findings = client.get("/api/v1/governance/findings?status=pending").json()
    finding_id = findings[1]["finding_id"]  # Second finding
    
    response = client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "rejected",
        "reviewer_name": "Bob Kumar (Principal Data Steward)",
        "note": "False positive. Ownership structure already documented in Confluence."
    })
    
    assert response.status_code == 200
    review_record = response.json()
    assert review_record["status"] == "rejected"


def test_review_persistence_needs_review(client):
    """Test human review persistence with needs_review decision."""
    findings = client.get("/api/v1/governance/findings?status=pending").json()
    finding_id = findings[0]["finding_id"]
    
    response = client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "needs_review",
        "reviewer_name": "Carol Martinez (Compliance Officer)",
        "note": "Requires legal team review before final approval."
    })
    
    assert response.status_code == 200
    review_record = response.json()
    assert review_record["status"] == "needs_review"


def test_audit_log_ordering(client):
    """Test audit log returns newest entries first."""
    # Perform some actions
    findings = client.get("/api/v1/governance/findings?status=pending").json()
    finding_id = findings[0]["finding_id"]
    
    client.post(f"/api/v1/governance/findings/{finding_id}/review", json={
        "decision": "approved",
        "reviewer_name": "Test Reviewer",
        "note": "Test review"
    })
    
    # Get audit log
    response = client.get("/api/v1/governance/audit-log?limit=10")
    assert response.status_code == 200
    audit_entries = response.json()
    
    assert len(audit_entries) >= 1
    
    # Verify newest first (timestamps should be descending)
    if len(audit_entries) >= 2:
        for i in range(len(audit_entries) - 1):
            ts1 = audit_entries[i]["timestamp"]
            ts2 = audit_entries[i + 1]["timestamp"]
            assert ts1 >= ts2, "Audit log should be ordered newest-first"
    
    # Verify review action present
    actions = [e["action"] for e in audit_entries]
    assert "finding_reviewed" in actions or "finding_created" in actions


def test_governance_to_trust_feedback_loop(client):
    """Test governance status visibly affects trust score based on finding status."""
    asset_id = "exec_finance_dashboard"
    
    # Step 1: Get baseline trust with 2 pending findings from seed
    response = client.get(f"/api/v1/trust/{asset_id}?intended_use=executive_financial_reporting")
    baseline_trust = response.json()
    baseline_governance = baseline_trust["dimensions"]["governance_status"]
    
    # Governance should be penalized by 2 pending findings: 1.0 - 0.20 - 0.20 = 0.60
    # But exec_finance_dashboard has no initial pending findings, so it starts at 1.0
    # Let's verify the penalty occurs after incident injection
    assert baseline_governance >= 0.80, f"Baseline governance should be high without exec findings, got {baseline_governance}"
    
    # Step 2: Inject incident (creates a pending finding on exec_finance_dashboard)
    inject_response = client.post("/api/v1/incidents/inject", json={
        "incident_type": "upstream_staleness",
        "target_asset_id": "raw_orders_db",
        "description": "Test staleness"
    })
    incident_finding_id = inject_response.json()["created_finding_id"]
    
    # Get trust after incident (now 1 pending finding on exec_finance_dashboard + active incident)
    response = client.get(f"/api/v1/trust/{asset_id}?intended_use=executive_financial_reporting")
    degraded_trust = response.json()
    degraded_governance = degraded_trust["dimensions"]["governance_status"]
    
    # Governance should be penalized: 1.0 - 0.20 = 0.80
    assert degraded_governance < baseline_governance, \
        f"Governance should drop after new finding: baseline={baseline_governance}, degraded={degraded_governance}"
    assert degraded_governance <= 0.85, f"Expected governance <= 0.85 with 1 pending finding, got {degraded_governance}"
    
    # Step 3: Review incident finding as "needs_review"
    client.post(f"/api/v1/governance/findings/{incident_finding_id}/review", json={
        "decision": "needs_review",
        "reviewer_name": "Test Reviewer",
        "note": "Requires infrastructure team follow-up"
    })
    
    # Get trust after needs_review (1 needs_review finding = -0.10 penalty instead of -0.20)
    response = client.get(f"/api/v1/trust/{asset_id}?intended_use=executive_financial_reporting")
    partial_trust = response.json()
    partial_governance = partial_trust["dimensions"]["governance_status"]
    
    # Governance should improve: 1.0 - 0.10 = 0.90
    assert partial_governance > degraded_governance, \
        f"Governance should improve after needs_review: degraded={degraded_governance}, partial={partial_governance}"
    
    # Step 4: Approve the finding
    client.post(f"/api/v1/governance/findings/{incident_finding_id}/review", json={
        "decision": "approved",
        "reviewer_name": "Test Reviewer",
        "note": "Issue resolved and documented"
    })
    
    # Get trust after approval (approved findings have no penalty)
    response = client.get(f"/api/v1/trust/{asset_id}?intended_use=executive_financial_reporting")
    improved_trust = response.json()
    improved_governance = improved_trust["dimensions"]["governance_status"]
    
    # Governance should fully recover: 1.0
    assert improved_governance > partial_governance, \
        f"Governance should fully improve after approval: partial={partial_governance}, improved={improved_governance}"
    assert improved_governance >= 0.95, f"Expected governance >= 0.95 after approval, got {improved_governance}"
    
    print(f"\nGovernance feedback loop verified:")
    print(f"  Baseline (no exec findings): {baseline_governance:.2f}")
    print(f"  After incident (1 pending): {degraded_governance:.2f}")
    print(f"  After needs_review: {partial_governance:.2f}")
    print(f"  After approved: {improved_governance:.2f}")


def test_audit_log_filtering_by_asset(client):
    """Test audit log filtering by asset_id."""
    response = client.get("/api/v1/governance/audit-log?asset_id=raw_orders_db")
    assert response.status_code == 200
    audit_entries = response.json()
    
    # Verify all entries related to raw_orders_db (or None for system-level actions)
    for entry in audit_entries:
        if entry["asset_id"] is not None:
            assert entry["asset_id"] == "raw_orders_db"
