from app.models.alert import Alert
from app.schemas.alert import AlertCreate, AlertUpdate
from app.services.crud_base import CRUDBase


class AlertService(CRUDBase[Alert, AlertCreate, AlertUpdate]):
    pass


alert_service = AlertService(Alert)
