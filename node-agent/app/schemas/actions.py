from pydantic import BaseModel, Field

from app.schemas.common import ActionBaseRequest


class DeploySiteRequest(ActionBaseRequest):
    account_id: str = Field(min_length=1, max_length=120)
    site_id: str = Field(min_length=1, max_length=120)
    domain: str = Field(min_length=3, max_length=255)
    runtime_profile: str = Field(default="php-default", min_length=1, max_length=64)


class RemoveSiteRequest(ActionBaseRequest):
    site_id: str = Field(min_length=1, max_length=120)
    remove_data: bool = False


class CreateDatabaseRequest(ActionBaseRequest):
    site_id: str = Field(min_length=1, max_length=120)
    database_name: str = Field(min_length=1, max_length=128)
    database_user: str = Field(min_length=1, max_length=128)


class BackupSiteRequest(ActionBaseRequest):
    site_id: str = Field(min_length=1, max_length=120)
    backup_type: str = Field(default="full", min_length=1, max_length=32)
    nas_path_hint: str | None = Field(default=None, max_length=512)


class RestoreSiteRequest(ActionBaseRequest):
    site_id: str = Field(min_length=1, max_length=120)
    backup_reference: str = Field(min_length=1, max_length=255)


class IssueSSLRequest(ActionBaseRequest):
    site_id: str = Field(min_length=1, max_length=120)
    domain: str = Field(min_length=3, max_length=255)


class RenewSSLRequest(ActionBaseRequest):
    site_id: str = Field(min_length=1, max_length=120)
    certificate_reference: str = Field(min_length=1, max_length=255)


class ReportHealthRequest(BaseModel):
    include_services: bool = Field(default=True)


class ReportMetricsRequest(BaseModel):
    include_system_metrics: bool = Field(default=True)
