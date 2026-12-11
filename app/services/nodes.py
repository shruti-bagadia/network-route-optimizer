"""Business logic for nodes."""

from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import BadRequestError, NotFoundError
from app.models import Edge, Node
from app.services.queries import active_edges, active_nodes


def list_nodes(session: Session) -> Sequence[Node]:
    return session.scalars(active_nodes().order_by(Node.id)).all()


def get_active_node_by_name(session: Session, name: str) -> Node:
    node = session.scalars(active_nodes().where(Node.name == name)).one_or_none()
    if node is None:
        raise BadRequestError(f"Node '{name}' not found")
    return node


def create_node(session: Session, name: str) -> Node:
    node = Node(name=name)
    session.add(node)
    try:
        session.commit()
    except IntegrityError:
        # The partial unique index on active names is the single source of truth (D-016).
        session.rollback()
        raise BadRequestError(f"Node '{name}' already exists") from None
    return node


def delete_node(session: Session, node_id: int) -> tuple[Node, list[Edge]]:
    """Soft-delete a node and every active edge touching it, in one transaction (D-008)."""
    node = session.scalars(active_nodes().where(Node.id == node_id)).one_or_none()
    if node is None:
        raise NotFoundError(f"Node {node_id} not found")

    touching = active_edges().where(or_(Edge.source_id == node_id, Edge.destination_id == node_id))
    edges = list(session.scalars(touching.order_by(Edge.id)))
    for row in (node, *edges):
        row.soft_delete()
    session.commit()
    return node, edges
