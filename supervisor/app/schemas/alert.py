from datetime import datetime

from pydantic import BaseModel

from app.models.alert import AlertSeverity, AlertStatus
from app.schemas.common import TimestampedResponse


class AlertCreate(BaseModel):
    source: str
    alert_type: str
    target_entity: str
    target_entity_id: str
    dedup_key: str
    message: str
    severity: AlertSeverity = AlertSeverity.WARNING
    status: AlertStatus = AlertStatus.OPEN


class AlertUpdate(BaseModel):
    message: str | None = None
    severity: AlertSeverity | None = None
    status: AlertStatus | None = None


class AlertRead(TimestampedResponse):
    source: str
    alert_type: str
    target_entity: str
    target_entity_id: str
    dedup_key: str
    incident_id: int | None
    message: str
    severity: AlertSeverity
    status: AlertStatus
    first_triggered_at: datetime | None
    last_triggered_at: datetime | None
    acknowledged_at: datetime | None
    resolved_at: datetime | None
