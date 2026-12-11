"""Shared base queries. All reads of nodes and edges start here so deleted rows stay hidden."""

from sqlalchemy import Select, false, select

from app.models import Edge, Node


def active_nodes() -> Select[tuple[Node]]:
    return select(Node).where(Node.is_deleted == false())


def active_edges() -> Select[tuple[Edge]]:
    return select(Edge).where(Edge.is_deleted == false())
