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


@pytest.fixture
def db_session(client):
    """A database session on the same in-memory database the client uses."""
    with client.app.state.session_factory() as session:
        yield session
