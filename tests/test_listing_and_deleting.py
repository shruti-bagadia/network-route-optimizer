"""API tests for the optional endpoints: GET/DELETE /nodes and GET/DELETE /edges."""

import pytest

from app.models import Edge, Node


def add_node(client, name):
    response = client.post("/nodes", json={"name": name})
    assert response.status_code == 201, response.json()
    return response.json()["id"]


def add_edge(client, source, destination, latency):
    body = {"source": source, "destination": destination, "latency": latency}
    response = client.post("/edges", json=body)
    assert response.status_code == 201, response.json()
    return response.json()["id"]


@pytest.fixture
def triangle(client):
    """A -> B -> C plus A -> C, with ids returned by name."""
    ids = {name: add_node(client, name) for name in ("A", "B", "C")}
    ids["A->B"] = add_edge(client, "A", "B", 1.0)
    ids["B->C"] = add_edge(client, "B", "C", 2.0)
    ids["A->C"] = add_edge(client, "A", "C", 10.0)
    return ids


# --- listing -------------------------------------------------------------------------------


def test_list_nodes_when_empty(client):
    response = client.get("/nodes")

    assert response.status_code == 200
    assert response.json() == []


def test_list_nodes_in_id_order(client, triangle):
    response = client.get("/nodes")

    assert response.status_code == 200
    assert response.json() == [
        {"id": triangle["A"], "name": "A"},
        {"id": triangle["B"], "name": "B"},
        {"id": triangle["C"], "name": "C"},
    ]


def test_list_edges_when_empty(client):
    response = client.get("/edges")

    assert response.status_code == 200
    assert response.json() == []


def test_list_edges_in_id_order(client, triangle):
    response = client.get("/edges")

    assert response.status_code == 200
    assert response.json() == [
        {"id": triangle["A->B"], "source": "A", "destination": "B", "latency": 1.0},
        {"id": triangle["B->C"], "source": "B", "destination": "C", "latency": 2.0},
        {"id": triangle["A->C"], "source": "A", "destination": "C", "latency": 10.0},
    ]


# --- deleting edges ------------------------------------------------------------------------


def test_delete_edge_returns_the_deleted_edge(client, triangle):
    response = client.delete(f"/edges/{triangle['B->C']}")

    assert response.status_code == 200
    assert response.json() == {
        "id": triangle["B->C"],
        "source": "B",
        "destination": "C",
        "latency": 2.0,
    }


def test_deleted_edge_is_hidden_from_list(client, triangle):
    client.delete(f"/edges/{triangle['B->C']}")

    listed = [edge["id"] for edge in client.get("/edges").json()]

    assert listed == [triangle["A->B"], triangle["A->C"]]


def test_delete_edge_is_soft(client, triangle, db_session):
    client.delete(f"/edges/{triangle['B->C']}")

    edge = db_session.get(Edge, triangle["B->C"])
    assert edge is not None
    assert edge.is_deleted is True
    assert edge.deleted_at is not None


def test_delete_unknown_edge_returns_404(client):
    response = client.delete("/edges/999")

    assert response.status_code == 404
    assert response.json() == {"error": "Edge 999 not found"}


def test_delete_edge_twice_returns_404(client, triangle):
    client.delete(f"/edges/{triangle['B->C']}")

    response = client.delete(f"/edges/{triangle['B->C']}")

    assert response.status_code == 404
    assert response.json() == {"error": f"Edge {triangle['B->C']} not found"}


INVALID_IDS = [
    pytest.param("abc", id="not an integer"),
    pytest.param("0", id="zero"),
    pytest.param("-1", id="negative"),
    pytest.param(str(2**63), id="beyond 64-bit range"),
    pytest.param(str(2**70), id="far beyond 64-bit range"),
]


@pytest.mark.parametrize("edge_id", INVALID_IDS)
def test_delete_edge_with_invalid_id_returns_400(client, edge_id):
    response = client.delete(f"/edges/{edge_id}")

    assert response.status_code == 400
    assert response.json()["error"].startswith("edge_id:")


def test_delete_edge_with_largest_valid_id_returns_404(client):
    response = client.delete(f"/edges/{2**63 - 1}")

    assert response.status_code == 404


def test_deleted_edge_can_be_recreated_with_new_id(client, triangle):
    client.delete(f"/edges/{triangle['B->C']}")

    response = client.post("/edges", json={"source": "B", "destination": "C", "latency": 5.0})

    assert response.status_code == 201
    assert response.json()["id"] != triangle["B->C"]


def test_routing_ignores_deleted_edge(client, triangle):
    client.delete(f"/edges/{triangle['B->C']}")

    response = client.post("/routes/shortest", json={"source": "A", "destination": "C"})

    assert response.json() == {"total_latency": 10.0, "path": ["A", "C"]}


# --- deleting nodes ------------------------------------------------------------------------


def test_delete_node_also_deletes_its_edges_and_lists_them(client, triangle):
    response = client.delete(f"/nodes/{triangle['B']}")

    assert response.status_code == 200
    assert response.json() == {
        "deleted_node": {"id": triangle["B"], "name": "B"},
        "deleted_edges": [
            {"id": triangle["A->B"], "source": "A", "destination": "B", "latency": 1.0},
            {"id": triangle["B->C"], "source": "B", "destination": "C", "latency": 2.0},
        ],
    }


def test_delete_node_without_edges_lists_no_edges(client):
    node_id = add_node(client, "Lonely")

    response = client.delete(f"/nodes/{node_id}")

    assert response.status_code == 200
    assert response.json() == {
        "deleted_node": {"id": node_id, "name": "Lonely"},
        "deleted_edges": [],
    }


def test_already_deleted_edges_are_not_listed_again(client, triangle):
    client.delete(f"/edges/{triangle['B->C']}")

    response = client.delete(f"/nodes/{triangle['B']}")

    assert [edge["id"] for edge in response.json()["deleted_edges"]] == [triangle["A->B"]]


def test_deleted_node_and_its_edges_are_hidden_from_lists(client, triangle):
    client.delete(f"/nodes/{triangle['B']}")

    assert [node["name"] for node in client.get("/nodes").json()] == ["A", "C"]
    assert [edge["id"] for edge in client.get("/edges").json()] == [triangle["A->C"]]


def test_delete_node_is_soft(client, triangle, db_session):
    client.delete(f"/nodes/{triangle['B']}")

    node = db_session.get(Node, triangle["B"])
    assert node.is_deleted is True
    assert node.deleted_at is not None
    for key in ("A->B", "B->C"):
        edge = db_session.get(Edge, triangle[key])
        assert edge.is_deleted is True
        assert edge.deleted_at is not None
    assert db_session.get(Edge, triangle["A->C"]).is_deleted is False


def test_delete_unknown_node_returns_404(client):
    response = client.delete("/nodes/999")

    assert response.status_code == 404
    assert response.json() == {"error": "Node 999 not found"}


def test_delete_node_twice_returns_404(client, triangle):
    client.delete(f"/nodes/{triangle['B']}")

    response = client.delete(f"/nodes/{triangle['B']}")

    assert response.status_code == 404
    assert response.json() == {"error": f"Node {triangle['B']} not found"}


@pytest.mark.parametrize("node_id", INVALID_IDS)
def test_delete_node_with_invalid_id_returns_400(client, node_id):
    response = client.delete(f"/nodes/{node_id}")

    assert response.status_code == 400
    assert response.json()["error"].startswith("node_id:")


def test_delete_node_with_largest_valid_id_returns_404(client):
    response = client.delete(f"/nodes/{2**63 - 1}")

    assert response.status_code == 404


def test_deleted_name_can_be_recreated_with_new_id(client, triangle, db_session):
    client.delete(f"/nodes/{triangle['B']}")

    response = client.post("/nodes", json={"name": "B"})

    assert response.status_code == 201
    assert response.json()["id"] != triangle["B"]
    assert db_session.get(Node, triangle["B"]).is_deleted is True


def test_route_through_deleted_node_uses_remaining_edges(client, triangle):
    client.delete(f"/nodes/{triangle['B']}")

    response = client.post("/routes/shortest", json={"source": "A", "destination": "C"})

    assert response.json() == {"total_latency": 10.0, "path": ["A", "C"]}


def test_route_to_deleted_node_returns_400(client, triangle):
    client.delete(f"/nodes/{triangle['B']}")

    response = client.post("/routes/shortest", json={"source": "A", "destination": "B"})

    assert response.status_code == 400
    assert response.json() == {"error": "Node 'B' not found"}


def test_edge_to_deleted_node_returns_400(client, triangle):
    client.delete(f"/nodes/{triangle['B']}")

    response = client.post("/edges", json={"source": "C", "destination": "B", "latency": 1.0})

    assert response.status_code == 400
    assert response.json() == {"error": "Node 'B' not found"}


def test_history_is_kept_after_node_is_deleted(client, triangle):
    client.post("/routes/shortest", json={"source": "A", "destination": "B"})

    client.delete(f"/nodes/{triangle['B']}")

    history = client.get("/routes/history", params={"destination": "B"}).json()
    assert [(entry["source"], entry["destination"]) for entry in history] == [("A", "B")]
