"""HTTP handlers for /routes."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.db import SessionDep
from app.schemas import HistoryEntry, HistoryFilters, RouteOut, RouteRequest
from app.services import history as history_service
from app.services import routes as route_service

router = APIRouter(prefix="/routes", tags=["routes"])


@router.post("/shortest", response_model=RouteOut)
def find_shortest_route(payload: RouteRequest, session: SessionDep):
    route = route_service.find_shortest_route(session, payload.source, payload.destination)
    return RouteOut(total_latency=route.total_latency, path=route.path)


@router.get("/history", response_model=list[HistoryEntry])
def list_history(filters: Annotated[HistoryFilters, Query()], session: SessionDep):
    return history_service.list_history(session, filters)
