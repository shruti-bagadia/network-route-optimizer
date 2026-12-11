# Requirements: Network Route Optimization API

Source: assignment brief (not included)
Design decisions: [decisions.md](decisions.md)

## 1. Purpose
A REST service that models a network as a graph. **Nodes** are servers. **Edges** are directed links weighted by **latency**. The service finds the lowest-latency route between two nodes and keeps a history of route queries that can be searched.

## 2. Scope

### Required endpoints
| # | Method | Path | Purpose | Success | Errors |
|---|---|---|---|---|---|
| 1 | POST | `/nodes` | Add a node `{name}` | 201 `{id, name}` | 400: name missing or duplicate |
| 2 | POST | `/edges` | Add an edge `{source, destination, latency}` | 201 `{id, source, destination, latency}` | 400: source/destination missing, latency ≤ 0, duplicate edge, node not found, edge from a node to itself |
| 3 | POST | `/routes/shortest` | Shortest route `{source, destination}` | 200 `{total_latency, path}` | 404: no path. 400: invalid or unknown node, source = destination |
| 4 | GET | `/routes/history` | List past route queries | 200 `[{id, source, destination, total_latency, path, created_at}]` | 400: bad filter values |

History filters (all optional): `source`, `destination`, `limit`, `date_from`, `date_to`.

### Optional endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | `/nodes` | List active nodes |
| GET | `/edges` | List active edges |
| DELETE | `/nodes/{id}` | Soft-delete a node and its connected edges. Returns 200 listing the deactivated edges; 404 if unknown or already deleted ([D-008](decisions.md#d-008)) |
| DELETE | `/edges/{id}` | Soft-delete an edge. Returns 200 with the deleted edge; 404 if unknown or already deleted ([D-017](decisions.md#d-017)) |

## 3. Functional rules
- **FR-1** Node names must be non-empty and unique among active nodes. Spaces at the ends are trimmed, and names are case-sensitive ([D-009](decisions.md#d-009), [D-016](decisions.md#d-016)).
- **FR-2** An edge must reference two existing, active, different nodes and have `0 < latency <= 1e9` ([D-010](decisions.md#d-010), [D-018](decisions.md#d-018)).
- **FR-3** At most one active edge per ordered pair (source, destination). Edges are directed ([D-003](decisions.md#d-003)).
- **FR-4** The shortest route minimises total latency, computed with Dijkstra ([D-004](decisions.md#d-004)). Source and destination must differ ([D-011](decisions.md#d-011)).
- **FR-5** If no path exists, return 404 `{"error": "No path exists between X and Y"}`.
- **FR-6** Every successful route query is saved to history with node names and a UTC timestamp ([D-005](decisions.md#d-005), [D-012](decisions.md#d-012)).
- **FR-7** History can be filtered by source, destination and date range, capped with `limit` (default 100, max 1000), newest first ([D-014](decisions.md#d-014)).
- **FR-8** All bad input returns 400 with body `{"error": "..."}` ([D-006](decisions.md#d-006), [D-007](decisions.md#d-007)).
- **FR-9** Deletes are soft (`is_deleted` + `deleted_at`). Deleted rows are hidden from lists and ignored by routing ([D-015](decisions.md#d-015)).
- **FR-10** `total_latency` is rounded to 2 decimal places ([D-013](decisions.md#d-013)).

## 4. Non-functional requirements
- **NFR-1** Easy to run: `pip install` and one command to start. No external services.
- **NFR-2** Data persists across restarts (SQLite) ([D-002](decisions.md#d-002)).
- **NFR-3** Clear layers: HTTP handlers → services → pure algorithm, kept separate.
- **NFR-4** Automated tests for the algorithm and every endpoint.
- **NFR-5** Interactive API docs at `/docs`.

## 5. Edge cases
| Case | Expected behaviour |
|---|---|
| Route from a node to itself (A→A) | 400 "Source and destination must be different nodes" ([D-011](decisions.md#d-011)) |
| Edge from a node to itself (A→A) | 400 ([D-010](decisions.md#d-010)) |
| Destination unreachable | 404 |
| Unknown or deleted source/destination | 400 "node not found" |
| Edge exists only as A→B; route B→A requested | 404 (edges are directed) |
| Delete a node that has edges | Node and edges are soft-deleted; edges listed in the response |
| Delete an already-deleted node or edge | 404 |
| `DELETE` with ID `0`, negative, or beyond 64-bit range | 400 |
| History `date_to=2026-02-20` (date only) | Includes the whole of 20 February ([D-014](decisions.md#d-014)) |
| History date that overflows when converted to UTC (`9999-12-31T23:00:00-05:00`) | 400 "Date is out of range" |
| Re-create "ServerA" after deleting it | Allowed; new node with a new ID ([D-016](decisions.md#d-016)) |
| History of a deleted node | Records are kept, because history stores names ([D-012](decisions.md#d-012)) |
| Float sums such as `1.1 + 2.2 = 3.3000000000000003` | Rounded to `3.3` ([D-013](decisions.md#d-013)) |
| `" ServerA "` vs `"ServerA"` | Same node after trimming |
| `"ServerA"` vs `"servera"` | Different nodes |

## 6. Open questions
No open questions. All decisions are **Accepted** in [decisions.md](decisions.md).

## 7. Out of scope
Authentication and authorisation, pagination beyond `limit`, database migrations (Alembic), deployment and containerisation, editing existing nodes or edges (PUT/PATCH), restoring deleted rows (undelete).
