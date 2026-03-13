from sqlalchemy.orm import Session

from app.models.account import Account, AccountStatus
from app.models.node import Node, NodeStatus


def seed_dev_data(db: Session) -> None:
    if not db.query(Node).first():
        db.add(
            Node(
                name="node-1",
                hostname="node-1.local",
                ip_address="10.0.0.11",
                status=NodeStatus.ONLINE,
            )
        )
    if not db.query(Account).first():
        db.add(
            Account(
                name="demo-account",
                contact_email="admin@example.com",
                status=AccountStatus.ACTIVE,
            )
        )
    db.commit()
