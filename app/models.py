"""SQLAlchemy ORM models."""

from datetime import UTC, datetime

from sqlalchemy import JSON, ForeignKey, Index, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utc_now() -> datetime:
    """Current UTC time as a naive datetime (SQLite does not store time zones).

    Truncated to whole seconds so the stored value matches what the API displays,
    which keeps inclusive date filters exact.
    """
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


class SoftDeleteMixin:
    """Rows are flagged as deleted instead of being removed (D-015)."""

    is_deleted: Mapped[bool] = mapped_column(default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(default=None)

    def soft_delete(self) -> None:
        self.is_deleted = True
        self.deleted_at = utc_now()


class Node(SoftDeleteMixin, Base):
    __tablename__ = "nodes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))


# Names are unique among active nodes only, so a deleted name can be reused (D-016).
Index(
    "uq_nodes_name_active",
    Node.name,
    unique=True,
    sqlite_where=Node.is_deleted == false(),
    postgresql_where=Node.is_deleted == false(),
)


class Edge(SoftDeleteMixin, Base):
    """A directed link from source to destination (D-003)."""

    __tablename__ = "edges"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"))
    destination_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"))
    latency: Mapped[float]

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


class RouteQuery(Base):
    """A successful shortest-route query (D-005). Stores names, not node IDs (D-012)."""

    __tablename__ = "route_queries"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(255), index=True)
    destination: Mapped[str] = mapped_column(String(255), index=True)
    total_latency: Mapped[float]
    path: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=utc_now, index=True)
