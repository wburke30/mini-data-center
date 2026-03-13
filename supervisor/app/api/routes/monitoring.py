from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import ip_allowlist_guard, verify_monitoring_token
from app.db.session import get_db
from app.schemas.monitoring import MonitoringIngestRequest
from app.schemas.node import NodeRead
from app.services.audit_service import audit_service
from app.services.monitoring_ingestion_service import monitoring_ingestion_service


def _ip_guard(request: Request) -> None:
    ip_allowlist_guard(get_settings().trusted_proxy_cidrs)(request)


router = APIRouter(dependencies=[Depends(verify_monitoring_token), Depends(_ip_guard)])


@router.post("/ingest", response_model=NodeRead)
def ingest_node_monitoring(payload: MonitoringIngestRequest, db: Session = Depends(get_db)) -> NodeRead:
    try:
        node = monitoring_ingestion_service.ingest(db, payload)
        audit_service.record(db, actor="node-agent", action="monitoring_ingest", target=f"node:{payload.node_id}")
        return node
    except ValueError as exc:
        audit_service.record(db, actor="node-agent", action="auth_or_validation_failure", details={"error": str(exc)})
        raise HTTPException(status_code=400, detail=str(exc)) from exc
