"""HTTP handlers for /edges."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.schemas import EdgeCreate, EdgeId, EdgeOut
from app.services import edges as edge_service

router = APIRouter(prefix="/edges", tags=["edges"])


@router.get("", response_model=list[EdgeOut])
def list_edges(session: Session = Depends(get_session)):
    return [EdgeOut.from_edge(edge) for edge in edge_service.list_edges(session)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=EdgeOut)
def create_edge(payload: EdgeCreate, session: Session = Depends(get_session)):
    edge = edge_service.create_edge(session, payload.source, payload.destination, payload.latency)
    return EdgeOut.from_edge(edge)


@router.delete("/{edge_id}", response_model=EdgeOut)
def delete_edge(edge_id: EdgeId, session: Session = Depends(get_session)):
    return EdgeOut.from_edge(edge_service.delete_edge(session, edge_id))
