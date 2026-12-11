"""API tests for POST /edges."""

import pytest


@pytest.fixture
def nodes(client):
    for name in ("ServerA", "ServerB"):
        client.post("/nodes", json={"name": name})


def test_create_edge_returns_201_with_node_names(client, nodes):
    response = client.post(
        "/edges", json={"source": "ServerA", "destination": "ServerB", "latency": 12.5}
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "source": "ServerA",
        "destination": "ServerB",
        "latency": 12.5,
    }


def test_node_names_are_trimmed(client, nodes):
    response = client.post(
        "/edges", json={"source": " ServerA ", "destination": " ServerB ", "latency": 1}
    )

    assert response.status_code == 201
    assert response.json()["source"] == "ServerA"
    assert response.json()["destination"] == "ServerB"


def test_integer_latency_is_accepted(client, nodes):
    response = client.post(
        "/edges", json={"source": "ServerA", "destination": "ServerB", "latency": 5}
    )

    assert response.status_code == 201
    assert response.json()["latency"] == 5


VALID_EDGE = {"source": "ServerA", "destination": "ServerB", "latency": 12.5}


@pytest.mark.parametrize(
    ("override", "field"),
    [
        pytest.param({"source": None}, "source", id="null source"),
        pytest.param({"source": ""}, "source", id="empty source"),
        pytest.param({"destination": "  "}, "destination", id="blank destination"),
        pytest.param({"latency": 0}, "latency", id="zero latency"),
        pytest.param({"latency": -3.5}, "latency", id="negative latency"),
        pytest.param({"latency": None}, "latency", id="null latency"),
        pytest.param({"latency": "12.5"}, "latency", id="string latency"),
        pytest.param({"latency": True}, "latency", id="boolean latency"),
        pytest.param({"latency": 1e9 + 1}, "latency", id="latency above maximum"),
        pytest.param({"latency": 1.7e308}, "latency", id="latency near float limit"),
    ],
)
def test_invalid_field_returns_400(client, nodes, override, field):
    response = client.post("/edges", json={**VALID_EDGE, **override})

    assert response.status_code == 400
    assert response.json()["error"].startswith(f"{field}:")


@pytest.mark.parametrize("field", ["source", "destination", "latency"])
def test_missing_field_returns_400(client, nodes, field):
    body = {key: value for key, value in VALID_EDGE.items() if key != field}

    response = client.post("/edges", json=body)

    assert response.status_code == 400
    assert response.json() == {"error": f"{field}: Field required"}


def test_infinite_latency_returns_400(client, nodes):
    response = client.post(
        "/edges",
        content='{"source": "ServerA", "destination": "ServerB", "latency": 1e999}',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json()["error"].startswith("latency:")


@pytest.mark.parametrize(
    ("override", "missing"),
    [
        pytest.param({"source": "Ghost"}, "Ghost", id="unknown source"),
        pytest.param({"destination": "Ghost"}, "Ghost", id="unknown destination"),
        pytest.param({"source": "serverA"}, "serverA", id="name differs only in case"),
    ],
)
def test_unknown_node_returns_400(client, nodes, override, missing):
    response = client.post("/edges", json={**VALID_EDGE, **override})

    assert response.status_code == 400
    assert response.json() == {"error": f"Node '{missing}' not found"}


def test_edge_from_node_to_itself_returns_400(client, nodes):
    response = client.post(
        "/edges", json={"source": "ServerA", "destination": "ServerA", "latency": 1}
    )

    assert response.status_code == 400
    assert response.json() == {"error": "Source and destination must be different nodes"}


def test_duplicate_edge_returns_400(client, nodes):
    client.post("/edges", json=VALID_EDGE)

    response = client.post("/edges", json={**VALID_EDGE, "latency": 99})

    assert response.status_code == 400
    assert response.json() == {"error": "Edge from 'ServerA' to 'ServerB' already exists"}


def test_reverse_direction_is_a_separate_edge(client, nodes):
    client.post("/edges", json=VALID_EDGE)

    response = client.post(
        "/edges", json={"source": "ServerB", "destination": "ServerA", "latency": 7.0}
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 2,
        "source": "ServerB",
        "destination": "ServerA",
        "latency": 7.0,
    }
