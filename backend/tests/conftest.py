"""Pytest configuration and fixtures."""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="function")
def client():
    """
    Function-scoped test client that resets state before each test.
    
    Ensures deterministic, isolated tests by calling /api/v1/incidents/reset
    to restore healthy baseline before each test function.
    """
    with TestClient(app) as test_client:
        # Reset to clean state before each test
        response = test_client.post("/api/v1/incidents/reset")
        assert response.status_code == 200, "Failed to reset state before test"
        
        yield test_client
