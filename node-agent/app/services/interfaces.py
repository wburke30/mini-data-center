from typing import Protocol

from app.schemas.actions import (
    BackupSiteRequest,
    CreateDatabaseRequest,
    DeploySiteRequest,
    IssueSSLRequest,
    RemoveSiteRequest,
    RenewSSLRequest,
    ReportHealthRequest,
    ReportMetricsRequest,
    RestoreSiteRequest,
)
from app.schemas.common import ActionResponse, BackupActionResponse


class NodeActionExecutor(Protocol):
    def deploy_site(self, request: DeploySiteRequest) -> ActionResponse: ...

    def remove_site(self, request: RemoveSiteRequest) -> ActionResponse: ...

    def create_database(self, request: CreateDatabaseRequest) -> ActionResponse: ...

    def backup_site(self, request: BackupSiteRequest) -> BackupActionResponse: ...

    def restore_site(self, request: RestoreSiteRequest) -> ActionResponse: ...

    def issue_ssl(self, request: IssueSSLRequest) -> ActionResponse: ...

    def renew_ssl(self, request: RenewSSLRequest) -> ActionResponse: ...

    def report_health(self, request: ReportHealthRequest) -> ActionResponse: ...

    def report_metrics(self, request: ReportMetricsRequest) -> ActionResponse: ...
