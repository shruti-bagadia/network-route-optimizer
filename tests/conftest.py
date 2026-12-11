"""Shared pytest fixtures."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    """A test client backed by a fresh, empty in-memory database."""
    app = create_app("sqlite://")
    with TestClient(app) as test_client:
        yield test_client
