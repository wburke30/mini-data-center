from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import verify_internal_api_token
from app.db.session import get_db
from app.schemas.alert import AlertCreate, AlertRead, AlertUpdate
from app.services.alert_lifecycle_service import alert_lifecycle_service
from app.services.alert_service import alert_service
from app.services.audit_service import audit_service

router = APIRouter()


@router.post("/", response_model=AlertRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_internal_api_token)])
def create_alert(payload: AlertCreate, db: Session = Depends(get_db)) -> AlertRead:
    return alert_service.create(db, obj_in=payload)


@router.get("/", response_model=list[AlertRead])
def list_alerts(db: Session = Depends(get_db)) -> list[AlertRead]:
    return alert_service.get_multi(db)


@router.get("/{alert_id}", response_model=AlertRead)
def get_alert(alert_id: int, db: Session = Depends(get_db)) -> AlertRead:
    obj = alert_service.get(db, alert_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Alert not found")
    return obj


@router.post("/{alert_id}/acknowledge", response_model=AlertRead, dependencies=[Depends(verify_internal_api_token)])
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)) -> AlertRead:
    obj = alert_service.get(db, alert_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert = alert_lifecycle_service.acknowledge_alert(db, obj)
    audit_service.record(db, actor="internal", action="alert_acknowledge", target=f"alert:{alert_id}")
    return alert


@router.post("/{alert_id}/resolve", response_model=AlertRead, dependencies=[Depends(verify_internal_api_token)])
def resolve_alert(alert_id: int, db: Session = Depends(get_db)) -> AlertRead:
    obj = alert_service.get(db, alert_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert = alert_lifecycle_service.resolve_alert(db, obj)
    audit_service.record(db, actor="internal", action="alert_resolve", target=f"alert:{alert_id}")
    return alert


@router.patch("/{alert_id}", response_model=AlertRead, dependencies=[Depends(verify_internal_api_token)])
def update_alert(alert_id: int, payload: AlertUpdate, db: Session = Depends(get_db)) -> AlertRead:
    obj = alert_service.get(db, alert_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert_service.update(db, db_obj=obj, obj_in=payload)
