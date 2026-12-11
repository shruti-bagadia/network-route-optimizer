"""Business logic for shortest-route queries."""

from sqlalchemy import false, select
from sqlalchemy.orm import Session, aliased

from app.algorithm import Edge as GraphEdge
from app.algorithm import Route, shortest_path
from app.errors import BadRequestError, NotFoundError
from app.models import Edge, Node, RouteQuery
from app.services.nodes import get_active_node_by_name


def load_active_graph(session: Session) -> list[GraphEdge]:
    """All active edges between active nodes, as (source name, destination name, latency)."""
    source, destination = aliased(Node), aliased(Node)
    rows = session.execute(
        select(source.name, destination.name, Edge.latency)
        .join(source, Edge.source_id == source.id)
        .join(destination, Edge.destination_id == destination.id)
        .where(
            Edge.is_deleted == false(),
            source.is_deleted == false(),
            destination.is_deleted == false(),
        )
    )
    return [tuple(row) for row in rows]


def find_shortest_route(session: Session, source: str, destination: str) -> Route:
    if source == destination:
        raise BadRequestError("Source and destination must be different nodes")  # D-011
    get_active_node_by_name(session, source)
    get_active_node_by_name(session, destination)

    route = shortest_path(load_active_graph(session), source, destination)
    if route is None:
        raise NotFoundError(f"No path exists between {source} and {destination}")  # FR-5

    rounded = Route(total_latency=round(route.total_latency, 2), path=route.path)  # D-013
    session.add(
        RouteQuery(
            source=source,
            destination=destination,
            total_latency=rounded.total_latency,
            path=rounded.path,
        )
    )
    session.commit()
    return rounded
