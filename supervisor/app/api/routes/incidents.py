from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.incident import IncidentCreate, IncidentRead, IncidentUpdate
from app.services.incident_service import incident_service

router = APIRouter()


@router.post("/", response_model=IncidentRead, status_code=status.HTTP_201_CREATED)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)) -> IncidentRead:
    return incident_service.create(db, obj_in=payload)


@router.get("/", response_model=list[IncidentRead])
def list_incidents(db: Session = Depends(get_db)) -> list[IncidentRead]:
    return incident_service.get_multi(db)


@router.get("/{incident_id}", response_model=IncidentRead)
def get_incident(incident_id: int, db: Session = Depends(get_db)) -> IncidentRead:
    obj = incident_service.get(db, incident_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Incident not found")
    return obj


@router.patch("/{incident_id}", response_model=IncidentRead)
def update_incident(incident_id: int, payload: IncidentUpdate, db: Session = Depends(get_db)) -> IncidentRead:
    obj = incident_service.get(db, incident_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident_service.update(db, db_obj=obj, obj_in=payload)
