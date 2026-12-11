"""HTTP handlers for /nodes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.schemas import EdgeOut, NodeCreate, NodeDeletion, NodeId, NodeOut
from app.services import nodes as node_service

router = APIRouter(prefix="/nodes", tags=["nodes"])


@router.get("", response_model=list[NodeOut])
def list_nodes(session: Session = Depends(get_session)):
    return node_service.list_nodes(session)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=NodeOut)
def create_node(payload: NodeCreate, session: Session = Depends(get_session)):
    return node_service.create_node(session, payload.name)


@router.delete("/{node_id}", response_model=NodeDeletion)
def delete_node(node_id: NodeId, session: Session = Depends(get_session)):
    node, edges = node_service.delete_node(session, node_id)
    return NodeDeletion(
        deleted_node=NodeOut.model_validate(node),
        deleted_edges=[EdgeOut.from_edge(edge) for edge in edges],
    )
