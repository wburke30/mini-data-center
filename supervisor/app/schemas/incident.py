from datetime import datetime

from pydantic import BaseModel

from app.models.incident import IncidentStatus
from app.schemas.common import TimestampedResponse


class IncidentCreate(BaseModel):
    title: str
    summary: str
    root_cause: str | None = None
    status: IncidentStatus = IncidentStatus.OPEN


class IncidentUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    root_cause: str | None = None
    status: IncidentStatus | None = None


class IncidentRead(TimestampedResponse):
    title: str
    summary: str
    root_cause: str | None
    opened_at: datetime | None
    resolved_at: datetime | None
    status: IncidentStatus
