"""HTTP handlers for /nodes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.schemas import NodeCreate, NodeOut
from app.services import nodes as node_service

router = APIRouter(prefix="/nodes", tags=["nodes"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=NodeOut)
def create_node(payload: NodeCreate, session: Session = Depends(get_session)):
    return node_service.create_node(session, payload.name)
