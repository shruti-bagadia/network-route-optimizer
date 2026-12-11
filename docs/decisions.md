# Decision Log

Each decision lists the options considered and a one-line reason.
**Status:** `Accepted` = confirmed. `Proposed` = default, still open to change.

| ID | Decision | Status |
|---|---|---|
| [D-001](#d-001) | FastAPI as framework | Accepted |
| [D-002](#d-002) | SQLite + SQLAlchemy 2.0 for storage | Accepted |
| [D-003](#d-003) | Edges are directed | Accepted |
| [D-004](#d-004) | Hand-written Dijkstra with a binary heap | Accepted |
| [D-005](#d-005) | History records successful queries only | Accepted |
| [D-006](#d-006) | Always return 400 for bad input | Accepted |
| [D-007](#d-007) | Uniform error body `{"error": ...}` | Accepted |
| [D-008](#d-008) | Deleting a node also deactivates its edges and lists them | Accepted |
| [D-009](#d-009) | Node names case-sensitive and trimmed | Accepted |
| [D-010](#d-010) | Reject edges from a node to itself | Accepted |
| [D-011](#d-011) | Reject a route from a node to itself with 400 | Accepted |
| [D-012](#d-012) | History stores node names, not IDs | Accepted |
| [D-013](#d-013) | Round `total_latency` to 2 decimal places | Accepted |
| [D-014](#d-014) | History filter defaults and ordering | Accepted |
| [D-015](#d-015) | Soft delete (`is_deleted` + `deleted_at`) | Accepted |
| [D-016](#d-016) | Names (and edges) can be re-created after deletion | Accepted |
| [D-017](#d-017) | `DELETE /edges/{id}` returns the deleted edge | Accepted |
| [D-018](#d-018) | Latency must be a JSON number in (0, 1e9] (no string coercion) | Accepted |

---

### D-001
**FastAPI as the web framework** · Accepted
- Options: FastAPI · Flask · Django REST Framework
- Reason: Pydantic validation and Swagger UI (`/docs`) come built in, with little boilerplate. Django is too heavy for this scope, and Flask needs extra libraries for validation.

### D-002
**SQLite + SQLAlchemy 2.0** · Accepted
- Options: SQLite + SQLAlchemy · in-memory dicts · PostgreSQL in Docker
- Reason: real persistence (history only makes sense if it survives restarts), uniqueness enforced by the database, and no setup for whoever reviews the code. Switching to Postgres is a change to `DATABASE_URL`.

### D-003
**Edges are directed** (A→B and B→A are separate edges) · Accepted
- Options: directed · undirected
- Reason: the spec names the fields `source` and `destination`. Directed edges also allow different latency in each direction and make "duplicate edge" clear.

### D-004
**Hand-written Dijkstra's algorithm with `heapq`** · Accepted
- Options: Dijkstra · BFS · Bellman-Ford · Floyd-Warshall · A* · `networkx`
- How it works: spread outward from the source, always settling the closest unvisited node next. Update a neighbour's cost when a cheaper way to reach it is found, and remember each node's predecessor so the path can be rebuilt.
- Reason: latency is always > 0 (the spec enforces it), which is exactly the condition Dijkstra needs to be correct. It answers one-source, one-destination, lowest-total-weight questions in O((V+E) log V).
  - BFS minimises hops, not latency.
  - Bellman-Ford is for negative weights and is slower (O(V·E)).
  - Floyd-Warshall computes every pair of nodes (O(V³)), which is overkill.
  - A* needs a distance heuristic we don't have.
  - `networkx` hides the logic being assessed.
- Implementation: a pure function with no web or database code, unit-tested on its own.

### D-005
**History records successful route queries only** · Accepted
- Options: successful only · also record 404s (null path and latency)
- Reason: matches the spec's history example, where every record has a path and latency, and keeps the schema free of null columns.

### D-006
**Always return 400 for bad input** · Accepted
- Options: 400 everywhere · FastAPI default 422 for schema errors
- Reason: the spec lists 400 for every input error. This needs one `RequestValidationError` handler.

### D-007
**Uniform error body `{"error": "<message>"}`** · Accepted
- Options: `{"error": ...}` · FastAPI default `{"detail": ...}`
- Reason: the spec's 404 example uses `error`, and one shape everywhere is simpler for clients.

### D-008
**Deleting a node also deactivates its edges and reports them** · Accepted
- Options: delete edges too · block with 409 until the edges are removed
- Behaviour: `DELETE /nodes/{id}` soft-deletes the node and every active edge where it is the source or destination ([D-015](#d-015)). Returns **200**:
  ```json
  {
    "deleted_node": {"id": 2, "name": "ServerB"},
    "deleted_edges": [
      {"id": 1, "source": "ServerA", "destination": "ServerB", "latency": 12.5}
    ]
  }
  ```
- Reason: the active graph never keeps edges that point to deleted nodes, and the caller sees exactly what was removed.

### D-009
**Node names are case-sensitive; spaces at the ends are trimmed** · Accepted
- Options: case-sensitive · case-insensitive
- Reason: the simplest rule, matching names exactly as given. Trimming stops `"ServerA "` from being a separate node by accident.

### D-010
**Reject edges from a node to itself (A→A) with 400** · Accepted
- Options: reject · allow
- Reason: a zero-hop loop with positive latency never helps a route, so it can only be a mistake.

### D-011
**Reject a route from a node to itself with 400** · Accepted
- Options: 200 with path `[A]` and latency 0 · 400
- Behaviour: `400 {"error": "Source and destination must be different nodes"}`
- Reason: asking for a route from a node to itself isn't a meaningful routing request, and a clear error is more helpful than a trivial answer.

### D-012
**History stores node names, not IDs** · Accepted
- Options: names (copied into the record) · node IDs (foreign keys)
- Reason: history is a snapshot of what was asked, needs no joins, and stays unambiguous even if a new node later reuses a deleted node's name ([D-016](#d-016)).

### D-013
**Round `total_latency` to 2 decimal places in responses** · Accepted
- Options: 6 decimals · 2 decimals · no rounding
- Context: the spec uses decimal latencies (`12.5`, `23.4`, `10.1`), and float sums can produce noise, e.g. `1.1 + 2.2 = 3.3000000000000003`.
- Reason: clean, readable output at the precision the spec uses. Rounding is applied only to the response and stored history; the algorithm works on full precision internally. Edge `latency` values are returned as given.

### D-014
**History query defaults** · Accepted
- `limit`: default 100, max 1000 (400 if out of range)
- `date_from` / `date_to`: ISO 8601 datetimes (e.g. `2026-02-20T14:32:00Z`), treated as UTC, both ends included
- A date without a time covers the whole day: `date_from=2026-02-20` starts at 00:00:00 and `date_to=2026-02-20` ends at 23:59:59.999999
- A date that falls outside the supported range once converted to UTC gets 400 "Date is out of range"
- Order: newest first (`created_at DESC`)
- Reason: keeps responses bounded, uses a standard date format, and shows recent queries first.

### D-015
**Soft delete for nodes and edges** · Accepted
- Options: hard delete (remove rows) · soft delete with `is_deleted` · `deleted_at` only · `is_deleted` + `deleted_at`
- Columns: `is_deleted BOOLEAN DEFAULT false`, `deleted_at TIMESTAMP NULL`
- Behaviour:
  - `DELETE` sets the flag and timestamp; rows are never removed.
  - `GET /nodes` and `GET /edges` return active rows only.
  - Shortest-route ignores deleted nodes and edges.
  - Referring to a deleted node (in a route or a new edge) gets 400 "node not found".
  - `DELETE` on an already-deleted or unknown ID gets 404.
- Reason: nothing is lost and you get an audit trail. The boolean is cheap to filter on, and the timestamp records when the delete happened. Cost: every read filters `is_deleted = false`, centralised in one helper.

### D-016
**A deleted node's name, or a deleted edge's pair, can be re-created** · Accepted
- Options: allow a new row · reactivate the old row · block forever
- Behaviour: POSTing `ServerA` after it was deleted creates a **new** node with a new ID; the old row stays deleted. The same applies to an edge between the same source and destination.
- Implementation: uniqueness covers **active rows only**, using partial unique indexes (supported by SQLite and Postgres):
  - `UNIQUE(name) WHERE is_deleted = false`
  - `UNIQUE(source_id, destination_id) WHERE is_deleted = false`
- Reason: deleting shouldn't permanently use up a name. A new ID keeps the old record's history separate from the new one.

### D-017
**`DELETE /edges/{id}` returns 200 with the deleted edge** · Accepted
- Options: 200 with the deleted edge · 204 No Content
- Behaviour: returns `{"id", "source", "destination", "latency"}` of the edge that was soft-deleted.
- Reason: consistent with `DELETE /nodes/{id}` ([D-008](#d-008)), which also reports what was removed.

### D-018
**Latency must be a finite JSON number greater than 0 and at most 1e9** · Accepted
- Options: strict (numbers only) · lax (also accept numeric strings such as `"12.5"`)
- Behaviour: strings, booleans, `null`, infinity and values above `1e9` get 400. Integers such as `5` are accepted.
- Reason: catches client mistakes early instead of silently converting them.
- Upper bound: without it, two valid latencies near the float limit (e.g. `1.7e308`) add up to infinity. Dijkstra then never improves on the starting value of infinity, and an existing route is reported as "No path". With every latency at most `1e9`, no route total can overflow.
