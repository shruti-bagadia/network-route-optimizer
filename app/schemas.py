"""Pydantic request and response models."""

import re
from datetime import UTC, date, datetime, time
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Path
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

if TYPE_CHECKING:
    from app.models import Edge

# Node names are trimmed and must be non-empty; case is preserved (D-009).
NodeName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]

# Latency must be a real number > 0 (FR-2). Strict: no coercion from strings or booleans.
# The upper bound keeps every route total finite: a sum of capped latencies cannot overflow (D-018).
MAX_LATENCY = 1e9
Latency = Annotated[float, Field(strict=True, gt=0, le=MAX_LATENCY, allow_inf_nan=False)]

# Row IDs in URLs must fit SQLite's signed 64-bit INTEGER, or the lookup itself fails.
MAX_ID = 2**63 - 1
NodeId = Annotated[int, Path(ge=1, le=MAX_ID)]
EdgeId = Annotated[int, Path(ge=1, le=MAX_ID)]

_DATE_ONLY = re.compile(r"\d{4}-\d{2}-\d{2}")


class NodeCreate(BaseModel):
    name: NodeName


class NodeOut(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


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


class NodeDeletion(BaseModel):
    """Response for DELETE /nodes/{id} (D-008)."""

    deleted_node: NodeOut
    deleted_edges: list[EdgeOut]


class RouteRequest(BaseModel):
    source: NodeName
    destination: NodeName


class RouteOut(BaseModel):
    total_latency: float
    path: list[str]


class HistoryEntry(BaseModel):
    id: int
    source: str
    destination: str
    total_latency: float
    path: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_serializer("created_at")
    def _as_utc_iso(self, value: datetime) -> str:
        # Stored as naive UTC; render like the spec: 2026-02-20T14:32:00Z
        return value.replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%SZ")


class HistoryFilters(BaseModel):
    """Query parameters for GET /routes/history (FR-7, D-014)."""

    source: NodeName | None = None
    destination: NodeName | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    date_from: datetime | None = None
    date_to: datetime | None = None

    @field_validator("date_to", mode="before")
    @classmethod
    def _date_only_to_end_of_day(cls, value: Any) -> Any:
        # A bare date as the upper bound means "up to the end of that day", so the day is included.
        if isinstance(value, str) and _DATE_ONLY.fullmatch(value):
            try:
                return datetime.combine(date.fromisoformat(value), time.max)
            except ValueError:
                return value  # Not a real date: let normal parsing report the error.
        return value

    @field_validator("date_from", "date_to")
    @classmethod
    def _to_naive_utc(cls, value: datetime | None) -> datetime | None:
        # History is stored as naive UTC; a value without a zone is already UTC.
        if value is None or value.tzinfo is None:
            return value
        try:
            return value.astimezone(UTC).replace(tzinfo=None)
        except OverflowError:
            # e.g. 9999-12-31T23:00:00-05:00 is past datetime.max once converted to UTC.
            raise PydanticCustomError("date_out_of_range", "Date is out of range") from None

    @model_validator(mode="after")
    def _check_date_range(self) -> "HistoryFilters":
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise PydanticCustomError("date_range", "date_from must not be later than date_to")
        return self
