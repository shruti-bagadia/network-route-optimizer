"""Business logic for nodes."""

from sqlalchemy import Select, false, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import BadRequestError
from app.models import Node


def active_nodes() -> Select[tuple[Node]]:
    """Base query for nodes that have not been soft-deleted (FR-9)."""
    return select(Node).where(Node.is_deleted == false())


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
