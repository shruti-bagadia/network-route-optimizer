# Network Route Optimizer

A REST API that models a network of servers as a directed graph and finds the
lowest-latency route between two servers. Every successful route query is
saved to a searchable history.

Built with FastAPI, SQLAlchemy 2.0 and SQLite. Routes are computed with a
hand-written Dijkstra's algorithm.

- Requirements: [docs/requirements.md](docs/requirements.md)
- Design decisions: [docs/decisions.md](docs/decisions.md)

## Quick start

Requires Python 3.12+.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements-dev.txt

uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for interactive API docs.

Data is stored in `network.db` (SQLite) in the directory you start the server from, and survives
restarts. Set `DATABASE_URL` to use a different database.

## Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/nodes` | Add a server `{name}` |
| GET | `/nodes` | List active servers |
| DELETE | `/nodes/{id}` | Soft-delete a server and its connected edges |
| POST | `/edges` | Add a directed link `{source, destination, latency}` |
| GET | `/edges` | List active links |
| DELETE | `/edges/{id}` | Soft-delete a link |
| POST | `/routes/shortest` | Find the lowest-latency route `{source, destination}` |
| GET | `/routes/history` | Past route queries, newest first |

History filters (all optional): `source`, `destination`, `date_from`, `date_to`
(ISO 8601, inclusive, UTC if no zone is given) and `limit` (default 100, max 1000).
A date without a time covers the whole day: `date_to=2026-02-20` includes everything up to
the end of 20 February.

## Example

```bash
curl -X POST localhost:8000/nodes -H "Content-Type: application/json" -d '{"name": "ServerA"}'
curl -X POST localhost:8000/nodes -H "Content-Type: application/json" -d '{"name": "ServerB"}'
curl -X POST localhost:8000/nodes -H "Content-Type: application/json" -d '{"name": "ServerD"}'

curl -X POST localhost:8000/edges -H "Content-Type: application/json" \
     -d '{"source": "ServerA", "destination": "ServerB", "latency": 12.5}'
curl -X POST localhost:8000/edges -H "Content-Type: application/json" \
     -d '{"source": "ServerB", "destination": "ServerD", "latency": 10.9}'

curl -X POST localhost:8000/routes/shortest -H "Content-Type: application/json" \
     -d '{"source": "ServerA", "destination": "ServerD"}'
# {"total_latency": 23.4, "path": ["ServerA", "ServerB", "ServerD"]}

curl "localhost:8000/routes/history?source=ServerA&limit=10"
# [{"id": 1, "source": "ServerA", "destination": "ServerD", "total_latency": 23.4,
#   "path": ["ServerA", "ServerB", "ServerD"], "created_at": "2026-02-20T14:32:00Z"}]
```

## Errors

Every error has the same body: `{"error": "<message>"}`.

| Status | When |
|---|---|
| 400 | Invalid input: missing or blank fields, `latency` not in (0, 1e9], unknown node, duplicate node or edge, source equal to destination, bad history filters, `DELETE` ID that is not a positive 64-bit integer |
| 404 | No path between the two nodes; unknown or already-deleted ID on `DELETE` |

## Behaviour notes

- **Edges are directed.** `A -> B` does not imply `B -> A`.
- **Names are trimmed and case-sensitive.** `" ServerA "` is `ServerA`, but `servera` is a different node.
- **Deletes are soft.** Deleted rows are hidden from lists and ignored by routing. A deleted name or edge can be created again and gets a new ID.
- **History stores names, not IDs**, so it stays readable after a node is deleted.
- **`total_latency` is rounded to 2 decimal places** in responses and history.

## Project layout

```
app/
  algorithm.py     Dijkstra's algorithm: pure function, no web or database code
  services/        Business rules (validation, soft delete, history)
  routers/         HTTP handlers
  models.py        SQLAlchemy tables
  schemas.py       Request and response models
  errors.py        Uniform {"error": ...} responses
  db.py, main.py   Database setup and app factory
tests/             pytest suite, one file per area
docs/              Requirements and decision log
```

## Running tests

```bash
pytest
```

Each test runs against a fresh in-memory SQLite database. The suite covers the
algorithm on its own, every endpoint, and persistence across restarts.
