"""Test health check endpoint."""
import pytest
from fastapi.testclient import TestClient
from main.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "PraanVayu"
    assert "version" in data
