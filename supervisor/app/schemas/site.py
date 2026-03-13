from pydantic import BaseModel

from app.models.site import SiteMetaStatus, SiteStatus
from app.schemas.common import TimestampedResponse


class SiteRead(TimestampedResponse):
    account_id: int
    node_id: int
    domain: str
    status: SiteStatus
    dns_status: SiteMetaStatus
    ssl_status: SiteMetaStatus
    monitoring_status: SiteMetaStatus
    backups_status: SiteMetaStatus


class SiteCreate(BaseModel):
    account_id: int
    node_id: int
    domain: str
