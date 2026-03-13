from sqlalchemy.orm import Session

from app.models.node import Node, NodeStatus


class MigrationTargetSelectionService:
    def select_target_node(self, db: Session, *, source_node_id: int) -> Node:
        node = (
            db.query(Node)
            .filter(Node.status == NodeStatus.ONLINE)
            .filter(Node.id != source_node_id)
            .order_by(Node.id.asc())
            .first()
        )
        if node is None:
            raise ValueError("No eligible target node available")
        return node


migration_target_selection_service = MigrationTargetSelectionService()
