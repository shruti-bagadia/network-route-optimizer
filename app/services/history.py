"""Business logic for route query history."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RouteQuery
from app.schemas import HistoryFilters


def list_history(session: Session, filters: HistoryFilters) -> Sequence[RouteQuery]:
    query = select(RouteQuery)
    if filters.source is not None:
        query = query.where(RouteQuery.source == filters.source)
    if filters.destination is not None:
        query = query.where(RouteQuery.destination == filters.destination)
    if filters.date_from is not None:
        query = query.where(RouteQuery.created_at >= filters.date_from)
    if filters.date_to is not None:
        query = query.where(RouteQuery.created_at <= filters.date_to)

    query = query.order_by(RouteQuery.created_at.desc(), RouteQuery.id.desc()).limit(filters.limit)
    return session.scalars(query).all()
