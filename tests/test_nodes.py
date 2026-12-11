"""API tests for POST /nodes."""

import pytest


def test_create_node_returns_201_with_id_and_name(client):
    response = client.post("/nodes", json={"name": "ServerA"})

    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "ServerA"}


def test_duplicate_name_returns_400(client):
    client.post("/nodes", json={"name": "ServerA"})

    response = client.post("/nodes", json={"name": "ServerA"})

    assert response.status_code == 400
    assert response.json() == {"error": "Node 'ServerA' already exists"}


def test_duplicate_after_trimming_returns_400(client):
    client.post("/nodes", json={"name": "ServerA"})

    response = client.post("/nodes", json={"name": " ServerA "})

    assert response.status_code == 400
    assert response.json() == {"error": "Node 'ServerA' already exists"}


def test_names_are_case_sensitive(client):
    client.post("/nodes", json={"name": "ServerA"})

    response = client.post("/nodes", json={"name": "servera"})

    assert response.status_code == 201
    assert response.json() == {"id": 2, "name": "servera"}


def test_name_is_trimmed(client):
    response = client.post("/nodes", json={"name": "  ServerA  "})

    assert response.status_code == 201
    assert response.json()["name"] == "ServerA"


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({}, id="missing name"),
        pytest.param({"name": ""}, id="empty name"),
        pytest.param({"name": "   "}, id="whitespace-only name"),
        pytest.param({"name": None}, id="null name"),
        pytest.param({"name": 123}, id="non-string name"),
    ],
)
def test_invalid_name_returns_400_with_error_body(client, body):
    response = client.post("/nodes", json=body)

    assert response.status_code == 400
    assert list(response.json()) == ["error"]
    assert "name" in response.json()["error"]


def test_malformed_json_returns_400_with_error_body(client):
    response = client.post(
        "/nodes", content="{not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert response.json() == {"error": "Request body is not valid JSON"}
