"""Application-level tests: persistence across restarts (NFR-2) and API docs (NFR-5)."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_data_survives_a_restart(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'network.db'}"

    with TestClient(create_app(database_url)) as client:
        for name in ("ServerA", "ServerB"):
            client.post("/nodes", json={"name": name})
        client.post("/edges", json={"source": "ServerA", "destination": "ServerB", "latency": 4.2})
        client.post("/routes/shortest", json={"source": "ServerA", "destination": "ServerB"})

    with TestClient(create_app(database_url)) as restarted:
        assert [node["name"] for node in restarted.get("/nodes").json()] == ["ServerA", "ServerB"]
        assert [edge["latency"] for edge in restarted.get("/edges").json()] == [4.2]
        [entry] = restarted.get("/routes/history").json()
        assert entry["path"] == ["ServerA", "ServerB"]


def test_interactive_docs_are_served(client):
    response = client.get("/docs")

    assert response.status_code == 200
    assert "swagger" in response.text.lower()


def test_openapi_schema_lists_every_endpoint(client):
    paths = client.get("/openapi.json").json()["paths"]

    assert set(paths) == {
        "/nodes",
        "/nodes/{node_id}",
        "/edges",
        "/edges/{edge_id}",
        "/routes/shortest",
        "/routes/history",
    }
    assert set(paths["/nodes"]) == {"get", "post"}
    assert set(paths["/nodes/{node_id}"]) == {"delete"}
    assert set(paths["/edges"]) == {"get", "post"}
    assert set(paths["/edges/{edge_id}"]) == {"delete"}
    assert set(paths["/routes/shortest"]) == {"post"}
    assert set(paths["/routes/history"]) == {"get"}
