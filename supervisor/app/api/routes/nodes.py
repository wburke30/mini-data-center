from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.node import NodeCreate, NodeRead, NodeUpdate
from app.services.node_service import node_service

router = APIRouter()


@router.post("/", response_model=NodeRead, status_code=status.HTTP_201_CREATED)
def create_node(payload: NodeCreate, db: Session = Depends(get_db)) -> NodeRead:
    return node_service.create(db, obj_in=payload)


@router.get("/", response_model=list[NodeRead])
def list_nodes(db: Session = Depends(get_db)) -> list[NodeRead]:
    return node_service.get_multi(db)


@router.get("/{node_id}", response_model=NodeRead)
def get_node(node_id: int, db: Session = Depends(get_db)) -> NodeRead:
    obj = node_service.get(db, node_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Node not found")
    return obj


@router.patch("/{node_id}", response_model=NodeRead)
def update_node(node_id: int, payload: NodeUpdate, db: Session = Depends(get_db)) -> NodeRead:
    obj = node_service.get(db, node_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Node not found")
    return node_service.update(db, db_obj=obj, obj_in=payload)


@router.delete("/{node_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_node(node_id: int, db: Session = Depends(get_db)) -> None:
    obj = node_service.delete(db, obj_id=node_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Node not found")
