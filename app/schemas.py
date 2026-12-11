"""Pydantic request and response models."""

from typing import TYPE_CHECKING, Annotated

from pydantic import BaseModel, Field, StringConstraints

if TYPE_CHECKING:
    from app.models import Edge

# Node names are trimmed and must be non-empty; case is preserved (D-009).
NodeName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]

# Latency must be a real number > 0 (FR-2). Strict: no coercion from strings or booleans.
Latency = Annotated[float, Field(strict=True, gt=0, allow_inf_nan=False)]


class NodeCreate(BaseModel):
    name: NodeName


class NodeOut(BaseModel):
    id: int
    name: str


class EdgeCreate(BaseModel):
    source: NodeName
    destination: NodeName
    latency: Latency


class EdgeOut(BaseModel):
    id: int
    source: str
    destination: str
    latency: float

    @classmethod
    def from_edge(cls, edge: "Edge") -> "EdgeOut":
        return cls(
            id=edge.id,
            source=edge.source.name,
            destination=edge.destination.name,
            latency=edge.latency,
        )


class RouteRequest(BaseModel):
    source: NodeName
    destination: NodeName


class RouteOut(BaseModel):
    total_latency: float
    path: list[str]
