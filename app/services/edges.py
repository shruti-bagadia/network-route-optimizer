"""Business logic for edges."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import BadRequestError
from app.models import Edge
from app.services.nodes import get_active_node_by_name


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
