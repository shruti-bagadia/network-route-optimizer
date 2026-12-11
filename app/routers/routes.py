"""HTTP handlers for /routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.schemas import RouteOut, RouteRequest
from app.services import routes as route_service

router = APIRouter(prefix="/routes", tags=["routes"])


@router.post("/shortest", response_model=RouteOut)
def find_shortest_route(payload: RouteRequest, session: Session = Depends(get_session)):
    route = route_service.find_shortest_route(session, payload.source, payload.destination)
    return RouteOut(total_latency=route.total_latency, path=route.path)
