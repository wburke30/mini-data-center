from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import verify_internal_api_token
from app.db.session import get_db
from app.models.backup import Backup
from app.schemas.backup import BackupRead, BackupStartRequest, BackupVerifyRequest
from app.services.audit_service import audit_service
from app.services.backup_orchestrator import backup_orchestrator

router = APIRouter()


@router.post("/start", response_model=BackupRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_internal_api_token)])
def start_backup_job(payload: BackupStartRequest, db: Session = Depends(get_db)) -> BackupRead:
    try:
        backup = backup_orchestrator.start_backup(
            db,
            site_id=payload.site_id,
            backup_type=payload.backup_type,
            requested_by=payload.requested_by,
        )
        audit_service.record(db, actor=payload.requested_by, action="backup_start", target=f"site:{payload.site_id}")
        return backup
    except ValueError as exc:
        audit_service.record(db, actor=payload.requested_by, action="backup_start_failed", details={"error": str(exc)})
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/", response_model=list[BackupRead])
def list_backups(db: Session = Depends(get_db)) -> list[BackupRead]:
    return db.query(Backup).order_by(Backup.id.desc()).all()


@router.get("/{backup_id}", response_model=BackupRead)
def get_backup(backup_id: int, db: Session = Depends(get_db)) -> BackupRead:
    backup = db.get(Backup, backup_id)
    if not backup:
        raise HTTPException(status_code=404, detail="Backup not found")
    return backup


@router.post("/{backup_id}/verify", response_model=BackupRead, dependencies=[Depends(verify_internal_api_token)])
def verify_backup_metadata(backup_id: int, payload: BackupVerifyRequest, db: Session = Depends(get_db)) -> BackupRead:
    try:
        return backup_orchestrator.verify_backup_metadata(db, backup_id, payload.verification_message)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
