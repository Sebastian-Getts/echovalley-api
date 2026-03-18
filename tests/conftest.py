"""
Pytest configuration
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="session")
def client():
    """Test client fixture"""
    return TestClient(app)