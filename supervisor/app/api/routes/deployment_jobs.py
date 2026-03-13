from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import verify_internal_api_token
from app.db.session import get_db
from app.models.deployment_job import DeploymentJob
from app.models.deployment_job_step import DeploymentJobStep
from app.schemas.deployment_job import (
    DeploymentJobDetailRead,
    DeploymentJobRead,
    ProvisioningRetryRequest,
    ProvisioningStartRequest,
)
from app.services.audit_service import audit_service
from app.services.provisioning_orchestrator import ProvisioningContext, provisioning_orchestrator

router = APIRouter()


@router.post("/provision", response_model=DeploymentJobRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_internal_api_token)])
def start_provisioning_job(payload: ProvisioningStartRequest, db: Session = Depends(get_db)) -> DeploymentJobRead:
    try:
        job = provisioning_orchestrator.start_job(
            db,
            ProvisioningContext(
                account_name=payload.account_name,
                contact_email=payload.contact_email,
                domain=payload.domain,
                requested_by=payload.requested_by,
            ),
        )
        audit_service.record(db, actor=payload.requested_by, action="provisioning_start", target=f"job:{job.id}")
        return job
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/", response_model=list[DeploymentJobRead])
def list_provisioning_jobs(db: Session = Depends(get_db)) -> list[DeploymentJobRead]:
    return db.query(DeploymentJob).order_by(DeploymentJob.id.desc()).all()


@router.get("/{job_id}", response_model=DeploymentJobDetailRead)
def get_provisioning_job(job_id: int, db: Session = Depends(get_db)) -> DeploymentJobDetailRead:
    job = db.get(DeploymentJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Provisioning job not found")
    steps = db.query(DeploymentJobStep).filter(DeploymentJobStep.job_id == job_id).order_by(DeploymentJobStep.id.asc()).all()
    return DeploymentJobDetailRead(
        id=job.id,
        account_id=job.account_id,
        site_id=job.site_id,
        status=job.status,
        requested_by=job.requested_by,
        current_step=job.current_step,
        last_error=job.last_error,
        created_at=job.created_at,
        updated_at=job.updated_at,
        steps=steps,
    )


@router.post("/{job_id}/retry", response_model=DeploymentJobRead, dependencies=[Depends(verify_internal_api_token)])
def retry_provisioning_job(job_id: int, payload: ProvisioningRetryRequest, db: Session = Depends(get_db)) -> DeploymentJobRead:
    try:
        return provisioning_orchestrator.retry_job(db, job_id, payload.requested_by)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
