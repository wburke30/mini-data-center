from sqlalchemy.orm import Session

from app.models.node import Node, NodeStatus


class NodeSelectionService:
    def select_node(self, db: Session) -> Node:
        node = (
            db.query(Node)
            .filter(Node.status == NodeStatus.ONLINE)
            .order_by(Node.id.asc())
            .first()
        )
        if node is None:
            raise ValueError("No eligible active node available")
        return node


node_selection_service = NodeSelectionService()
