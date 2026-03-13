from app.models.incident import Incident
from app.schemas.incident import IncidentCreate, IncidentUpdate
from app.services.crud_base import CRUDBase


class IncidentService(CRUDBase[Incident, IncidentCreate, IncidentUpdate]):
    pass


incident_service = IncidentService(Incident)
