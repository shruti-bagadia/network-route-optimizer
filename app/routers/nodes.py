"""HTTP handlers for /nodes."""

from fastapi import APIRouter, status

from app.db import SessionDep
from app.schemas import EdgeOut, NodeCreate, NodeDeletion, NodeId, NodeOut
from app.services import nodes as node_service

router = APIRouter(prefix="/nodes", tags=["nodes"])


@router.get("", response_model=list[NodeOut])
def list_nodes(session: SessionDep):
    return node_service.list_nodes(session)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=NodeOut)
def create_node(payload: NodeCreate, session: SessionDep):
    return node_service.create_node(session, payload.name)


@router.delete("/{node_id}", response_model=NodeDeletion)
def delete_node(node_id: NodeId, session: SessionDep):
    node, edges = node_service.delete_node(session, node_id)
    return NodeDeletion(
        deleted_node=NodeOut.model_validate(node),
        deleted_edges=[EdgeOut.from_edge(edge) for edge in edges],
    )
