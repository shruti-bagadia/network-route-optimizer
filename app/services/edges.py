"""Business logic for edges."""

from collections.abc import Sequence

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import BadRequestError, NotFoundError
from app.models import Edge
from app.services.nodes import get_active_node_by_name
from app.services.queries import active_edges


def list_edges(session: Session) -> Sequence[Edge]:
    return session.scalars(active_edges().order_by(Edge.id)).all()


def create_edge(session: Session, source: str, destination: str, latency: float) -> Edge:
    if source == destination:
        raise BadRequestError("Source and destination must be different nodes")  # D-010
    source_node = get_active_node_by_name(session, source)
    destination_node = get_active_node_by_name(session, destination)
    edge = Edge(source=source_node, destination=destination_node, latency=latency)
    session.add(edge)
    try:
        session.commit()
    except IntegrityError:
        # The partial unique index on active (source, destination) pairs is the source of truth.
        session.rollback()
        raise BadRequestError(f"Edge from '{source}' to '{destination}' already exists") from None
    return edge


def delete_edge(session: Session, edge_id: int) -> Edge:
    edge = session.scalars(active_edges().where(Edge.id == edge_id)).one_or_none()
    if edge is None:
        raise NotFoundError(f"Edge {edge_id} not found")
    edge.soft_delete()
    session.commit()
    return edge
