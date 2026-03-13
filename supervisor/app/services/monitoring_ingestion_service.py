from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.node import Node, NodeHealthState, NodeStatus
from app.models.node_metric import NodeMetric
from app.schemas.monitoring import MonitoringIngestRequest
from app.services.alert_evaluator_service import alert_evaluator_service


class MonitoringIngestionService:
    def ingest(self, db: Session, payload: MonitoringIngestRequest) -> Node:
        node = db.get(Node, payload.node_id)
        if node is None:
            raise ValueError("Node not found")

        node.health_state = payload.health_state
        node.last_seen_at = datetime.now(timezone.utc)
        node.last_heartbeat_at = payload.heartbeat_at
        node.status = NodeStatus.ONLINE if payload.health_state in {
            NodeHealthState.ONLINE,
            NodeHealthState.DEGRADED,
        } else NodeStatus.OFFLINE
        db.add(node)
        db.commit()

        metric_points = {
            "cpu_usage": payload.metrics.cpu_usage,
            "memory_usage": payload.metrics.memory_usage,
            "disk_usage": payload.metrics.disk_usage,
        }
        if payload.metrics.temperature is not None:
            metric_points["temperature"] = payload.metrics.temperature

        for metric_name, metric_value in metric_points.items():
            db.add(
                NodeMetric(
                    node_id=node.id,
                    metric_name=metric_name,
                    metric_value=float(metric_value),
                    metric_timestamp=payload.metrics.sampled_at,
                    service_summary=payload.metrics.service_health_summary,
                )
            )
        db.commit()

        alert_evaluator_service.evaluate_node_metrics(
            db,
            node=node,
            cpu_usage=payload.metrics.cpu_usage,
            memory_usage=payload.metrics.memory_usage,
            disk_usage=payload.metrics.disk_usage,
        )
        alert_evaluator_service.evaluate_backup_conditions(db)
        alert_evaluator_service.evaluate_ssl_placeholder(db)

        db.refresh(node)
        return node


monitoring_ingestion_service = MonitoringIngestionService()
