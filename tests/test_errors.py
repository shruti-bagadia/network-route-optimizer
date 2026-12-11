"""Every error response uses the same {"error": "<message>"} body (D-007)."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_unknown_url_returns_404_with_error_body(client):
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}


def test_unsupported_method_returns_405_with_error_body(client):
    response = client.put("/nodes")

    assert response.status_code == 405
    assert response.json() == {"error": "Method Not Allowed"}


def test_unexpected_exception_returns_500_without_internal_details():
    app = create_app("sqlite://")

    @app.get("/boom")
    def boom():
        raise RuntimeError("secret internal detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/boom")

    assert response.status_code == 500
    assert response.json() == {"error": "Internal server error"}
