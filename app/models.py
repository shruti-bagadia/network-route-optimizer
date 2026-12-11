"""SQLAlchemy ORM models."""

from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Node(Base):
    __tablename__ = "nodes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    is_deleted: Mapped[bool] = mapped_column(default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(default=None)


# Names are unique among active nodes only, so a deleted name can be reused (D-016).
Index(
    "uq_nodes_name_active",
    Node.name,
    unique=True,
    sqlite_where=Node.is_deleted == false(),
    postgresql_where=Node.is_deleted == false(),
)


class Edge(Base):
    """A directed link from source to destination (D-003)."""

    __tablename__ = "edges"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"))
    destination_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"))
    latency: Mapped[float]
    is_deleted: Mapped[bool] = mapped_column(default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(default=None)

    source: Mapped[Node] = relationship(foreign_keys=[source_id], lazy="joined")
    destination: Mapped[Node] = relationship(foreign_keys=[destination_id], lazy="joined")


# At most one active edge per ordered (source, destination) pair (FR-3, D-016).
Index(
    "uq_edges_pair_active",
    Edge.source_id,
    Edge.destination_id,
    unique=True,
    sqlite_where=Edge.is_deleted == false(),
    postgresql_where=Edge.is_deleted == false(),
)
