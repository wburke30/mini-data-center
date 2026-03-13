from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import verify_internal_api_token
from app.db.session import get_db
from app.models.migration_job import MigrationJob
from app.models.migration_job_step import MigrationJobStep
from app.schemas.migration import (
    MigrationJobDetailRead,
    MigrationJobRead,
    MigrationRetryRequest,
    MigrationRollbackRequest,
    MigrationStartRequest,
)
from app.services.audit_service import audit_service
from app.services.migration_orchestrator import MigrationContext, migration_orchestrator

router = APIRouter()


@router.post("/start", response_model=MigrationJobRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_internal_api_token)])
def start_migration_job(payload: MigrationStartRequest, db: Session = Depends(get_db)) -> MigrationJobRead:
    try:
        job = migration_orchestrator.start_migration(db, MigrationContext(site_id=payload.site_id, requested_by=payload.requested_by))
        audit_service.record(db, actor=payload.requested_by, action="migration_start", target=f"migration:{job.id}")
        return job
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/", response_model=list[MigrationJobRead])
def list_migration_jobs(db: Session = Depends(get_db)) -> list[MigrationJobRead]:
    return db.query(MigrationJob).order_by(MigrationJob.id.desc()).all()


@router.get("/{job_id}", response_model=MigrationJobDetailRead)
def get_migration_job(job_id: int, db: Session = Depends(get_db)) -> MigrationJobDetailRead:
    job = db.get(MigrationJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Migration job not found")
    steps = db.query(MigrationJobStep).filter(MigrationJobStep.migration_job_id == job_id).order_by(MigrationJobStep.id.asc()).all()
    return MigrationJobDetailRead(
        id=job.id, source_node_id=job.source_node_id, target_node_id=job.target_node_id, account_id=job.account_id,
        site_id=job.site_id, status=job.status, current_step=job.current_step, failure_details=job.failure_details,
        backup_id=job.backup_id, backup_reference=job.backup_reference, verification_message=job.verification_message,
        routing_switch_state=job.routing_switch_state, rollback_status=job.rollback_status, rollback_notes=job.rollback_notes,
        started_at=job.started_at, completed_at=job.completed_at, created_at=job.created_at, updated_at=job.updated_at, steps=steps,
    )


@router.post("/{job_id}/retry", response_model=MigrationJobRead, dependencies=[Depends(verify_internal_api_token)])
def retry_migration_job(job_id: int, payload: MigrationRetryRequest, db: Session = Depends(get_db)) -> MigrationJobRead:
    try:
        return migration_orchestrator.retry_migration(db, job_id, payload.requested_by)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{job_id}/rollback", response_model=MigrationJobRead, dependencies=[Depends(verify_internal_api_token)])
def rollback_migration_job(job_id: int, payload: MigrationRollbackRequest, db: Session = Depends(get_db)) -> MigrationJobRead:
    try:
        return migration_orchestrator.mark_rollback(db, job_id, payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
