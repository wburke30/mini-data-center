from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import verify_internal_api_token
from app.db.session import get_db
from app.models.disaster_recovery_job import DisasterRecoveryJob
from app.models.disaster_recovery_job_step import DisasterRecoveryJobStep
from app.schemas.disaster_recovery import (
    DisasterRecoveryAbandonRequest,
    DisasterRecoveryJobDetailRead,
    DisasterRecoveryJobRead,
    DisasterRecoveryRetryRequest,
    DisasterRecoveryScenarioRead,
    DisasterRecoveryStartRequest,
)
from app.services.audit_service import audit_service
from app.services.disaster_recovery_orchestrator import (
    DisasterRecoveryContext,
    disaster_recovery_orchestrator,
)

router = APIRouter()


@router.get("/scenarios", response_model=list[DisasterRecoveryScenarioRead])
def list_supported_recovery_scenarios() -> list[DisasterRecoveryScenarioRead]:
    return [DisasterRecoveryScenarioRead(**item) for item in disaster_recovery_orchestrator.supported_scenarios()]


@router.post(
    "/start",
    response_model=DisasterRecoveryJobRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_internal_api_token)],
)
def start_disaster_recovery_job(payload: DisasterRecoveryStartRequest, db: Session = Depends(get_db)) -> DisasterRecoveryJobRead:
    try:
        job = disaster_recovery_orchestrator.start_recovery(
            db,
            DisasterRecoveryContext(
                scenario=payload.scenario,
                requested_by=payload.requested_by,
                site_id=payload.site_id,
                backup_id=payload.backup_id,
                target_node_id=payload.target_node_id,
                force_alternate_node=payload.force_alternate_node,
                operator_notes=payload.operator_notes,
            ),
        )
        audit_service.record(db, actor=payload.requested_by, action="disaster_recovery_start", target=f"dr:{job.id}")
        return job
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/", response_model=list[DisasterRecoveryJobRead])
def list_disaster_recovery_jobs(db: Session = Depends(get_db)) -> list[DisasterRecoveryJobRead]:
    return db.query(DisasterRecoveryJob).order_by(DisasterRecoveryJob.id.desc()).all()


@router.get("/{job_id}", response_model=DisasterRecoveryJobDetailRead)
def get_disaster_recovery_job(job_id: int, db: Session = Depends(get_db)) -> DisasterRecoveryJobDetailRead:
    job = db.get(DisasterRecoveryJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Disaster recovery job not found")
    steps = (
        db.query(DisasterRecoveryJobStep)
        .filter(DisasterRecoveryJobStep.disaster_recovery_job_id == job_id)
        .order_by(DisasterRecoveryJobStep.id.asc())
        .all()
    )
    return DisasterRecoveryJobDetailRead(
        id=job.id,
        scenario=job.scenario,
        site_id=job.site_id,
        account_id=job.account_id,
        source_node_id=job.source_node_id,
        target_node_id=job.target_node_id,
        backup_id=job.backup_id,
        status=job.status,
        current_step=job.current_step,
        failure_details=job.failure_details,
        verification_summary=job.verification_summary,
        routing_switch_state=job.routing_switch_state,
        rollback_status=job.rollback_status,
        rollback_notes=job.rollback_notes,
        operator_notes=job.operator_notes,
        started_at=job.started_at,
        completed_at=job.completed_at,
        created_at=job.created_at,
        updated_at=job.updated_at,
        steps=steps,
    )


@router.post("/{job_id}/retry", response_model=DisasterRecoveryJobRead, dependencies=[Depends(verify_internal_api_token)])
def retry_disaster_recovery_job(
    job_id: int,
    payload: DisasterRecoveryRetryRequest,
    db: Session = Depends(get_db),
) -> DisasterRecoveryJobRead:
    try:
        job = disaster_recovery_orchestrator.retry_recovery(db, job_id, payload.requested_by)
        audit_service.record(db, actor=payload.requested_by, action="disaster_recovery_retry", target=f"dr:{job.id}")
        return job
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{job_id}/abandon", response_model=DisasterRecoveryJobRead, dependencies=[Depends(verify_internal_api_token)])
def abandon_disaster_recovery_job(
    job_id: int,
    payload: DisasterRecoveryAbandonRequest,
    db: Session = Depends(get_db),
) -> DisasterRecoveryJobRead:
    try:
        job = disaster_recovery_orchestrator.abandon_recovery(db, job_id, payload.notes)
        audit_service.record(db, actor="internal-operator", action="disaster_recovery_abandon", target=f"dr:{job.id}")
        return job
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
