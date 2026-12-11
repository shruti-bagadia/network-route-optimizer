"""API tests for POST /routes/shortest."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models import RouteQuery


def add_nodes(client, *names):
    for name in names:
        client.post("/nodes", json={"name": name})


def add_edge(client, source, destination, latency):
    response = client.post(
        "/edges", json={"source": source, "destination": destination, "latency": latency}
    )
    assert response.status_code == 201, response.json()


@pytest.fixture
def network(client):
    """ServerA reaches ServerD three ways; ServerB->ServerD is cheapest. ServerE is isolated."""
    add_nodes(client, "ServerA", "ServerB", "ServerC", "ServerD", "ServerE")
    add_edge(client, "ServerA", "ServerB", 12.5)
    add_edge(client, "ServerB", "ServerD", 10.9)
    add_edge(client, "ServerA", "ServerC", 5.0)
    add_edge(client, "ServerC", "ServerD", 20.0)
    add_edge(client, "ServerA", "ServerD", 30.0)


def find_route(client, source, destination):
    return client.post("/routes/shortest", json={"source": source, "destination": destination})


def test_returns_lowest_latency_route(client, network):
    response = find_route(client, "ServerA", "ServerD")

    assert response.status_code == 200
    assert response.json() == {
        "total_latency": 23.4,
        "path": ["ServerA", "ServerB", "ServerD"],
    }


def test_unreachable_destination_returns_404(client, network):
    response = find_route(client, "ServerA", "ServerE")

    assert response.status_code == 404
    assert response.json() == {"error": "No path exists between ServerA and ServerE"}


def test_edges_are_one_way(client, network):
    response = find_route(client, "ServerD", "ServerA")

    assert response.status_code == 404
    assert response.json() == {"error": "No path exists between ServerD and ServerA"}


def test_same_source_and_destination_returns_400(client, network):
    response = find_route(client, "ServerA", "ServerA")

    assert response.status_code == 400
    assert response.json() == {"error": "Source and destination must be different nodes"}


@pytest.mark.parametrize(
    ("source", "destination", "missing"),
    [
        pytest.param("Ghost", "ServerD", "Ghost", id="unknown source"),
        pytest.param("ServerA", "Ghost", "Ghost", id="unknown destination"),
        pytest.param("servera", "ServerD", "servera", id="name differs only in case"),
    ],
)
def test_unknown_node_returns_400(client, network, source, destination, missing):
    response = find_route(client, source, destination)

    assert response.status_code == 400
    assert response.json() == {"error": f"Node '{missing}' not found"}


@pytest.mark.parametrize("field", ["source", "destination"])
def test_missing_field_returns_400(client, network, field):
    body = {"source": "ServerA", "destination": "ServerD"}
    del body[field]

    response = client.post("/routes/shortest", json=body)

    assert response.status_code == 400
    assert response.json() == {"error": f"{field}: Field required"}


def test_node_names_are_trimmed(client, network):
    response = find_route(client, " ServerA ", " ServerD ")

    assert response.status_code == 200
    assert response.json()["path"] == ["ServerA", "ServerB", "ServerD"]


def test_total_latency_is_rounded_to_two_decimals(client):
    add_nodes(client, "X", "Y", "Z")
    add_edge(client, "X", "Y", 1.1)
    add_edge(client, "Y", "Z", 2.2)  # 1.1 + 2.2 == 3.3000000000000003 in floating point

    response = find_route(client, "X", "Z")

    assert response.status_code == 200
    assert response.json()["total_latency"] == 3.3


def saved_queries(db_session):
    return db_session.scalars(select(RouteQuery)).all()


def test_successful_query_is_saved_to_history(client, network, db_session):
    before = datetime.now(UTC)

    find_route(client, "ServerA", "ServerD")

    [query] = saved_queries(db_session)
    assert query.source == "ServerA"
    assert query.destination == "ServerD"
    assert query.total_latency == 23.4
    assert query.path == ["ServerA", "ServerB", "ServerD"]
    created_at = query.created_at.replace(tzinfo=UTC)  # stored as naive UTC
    assert before - timedelta(seconds=1) <= created_at <= datetime.now(UTC)


def test_history_stores_rounded_total(client, db_session):
    add_nodes(client, "X", "Y", "Z")
    add_edge(client, "X", "Y", 1.1)
    add_edge(client, "Y", "Z", 2.2)

    find_route(client, "X", "Z")

    [query] = saved_queries(db_session)
    assert query.total_latency == 3.3


@pytest.mark.parametrize(
    ("source", "destination"),
    [
        pytest.param("ServerA", "ServerE", id="no path (404)"),
        pytest.param("ServerA", "ServerA", id="same node (400)"),
        pytest.param("Ghost", "ServerD", id="unknown node (400)"),
    ],
)
def test_failed_query_is_not_saved(client, network, db_session, source, destination):
    find_route(client, source, destination)

    assert saved_queries(db_session) == []
