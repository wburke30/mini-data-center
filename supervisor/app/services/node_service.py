from app.models.node import Node
from app.schemas.node import NodeCreate, NodeUpdate
from app.services.crud_base import CRUDBase


class NodeService(CRUDBase[Node, NodeCreate, NodeUpdate]):
    pass


node_service = NodeService(Node)
