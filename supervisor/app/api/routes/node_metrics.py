from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.node_metric import NodeMetric
from app.schemas.monitoring import NodeMetricRead

router = APIRouter()


@router.get("/nodes/{node_id}", response_model=list[NodeMetricRead])
def list_node_metrics(node_id: int, db: Session = Depends(get_db)) -> list[NodeMetricRead]:
    return (
        db.query(NodeMetric)
        .filter(NodeMetric.node_id == node_id)
        .order_by(NodeMetric.metric_timestamp.desc())
        .all()
    )
