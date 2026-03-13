import hashlib
import uuid

from app.core.config import get_settings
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


class MockNodeActionExecutor:
    """Safe mock executor for phased delivery; no real provisioning actions."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _response(
        self,
        *,
        action: str,
        message: str,
        operation_id: str | None = None,
        deployment_id: str | None = None,
        backup_id: str | None = None,
    ) -> ActionResponse:
        return ActionResponse(
            success=True,
            action=action,
            node_id=self.settings.node_id,
            message=message,
            operation_id=operation_id or str(uuid.uuid4()),
            deployment_id=deployment_id,
            backup_id=backup_id,
        )

    def deploy_site(self, request: DeploySiteRequest) -> ActionResponse:
        return self._response(
            action="deploy_site",
            message=f"Mock deploy prepared for site {request.site_id} ({request.domain})",
            deployment_id=f"dep-{request.site_id}",
        )

    def remove_site(self, request: RemoveSiteRequest) -> ActionResponse:
        return self._response(action="remove_site", message=f"Mock remove prepared for site {request.site_id}")

    def create_database(self, request: CreateDatabaseRequest) -> ActionResponse:
        return self._response(
            action="create_database",
            message=f"Mock database creation prepared for {request.database_name}",
        )

    def backup_site(self, request: BackupSiteRequest) -> BackupActionResponse:
        backup_id = f"bkp-{request.site_id}-{request.backup_type}"
        storage_base = request.nas_path_hint or self.settings.nas_path_prefix
        storage_path = f"{storage_base.rstrip('/')}/site-{request.site_id}/{backup_id}.tar.zst"
        checksum = hashlib.sha256(storage_path.encode("utf-8")).hexdigest()
        size_bytes = len(storage_path.encode("utf-8")) * 1024
        return BackupActionResponse(
            success=True,
            action="backup_site",
            node_id=self.settings.node_id,
            message=f"Mock backup prepared for site {request.site_id}",
            operation_id=str(uuid.uuid4()),
            backup_id=backup_id,
            checksum=checksum,
            storage_path=storage_path,
            size_bytes=size_bytes,
            external_reference_id=f"node-{backup_id}",
        )

    def restore_site(self, request: RestoreSiteRequest) -> ActionResponse:
        return self._response(
            action="restore_site",
            message=f"Mock restore simulation prepared for site {request.site_id} from {request.backup_reference}",
        )

    def issue_ssl(self, request: IssueSSLRequest) -> ActionResponse:
        return self._response(action="issue_ssl", message=f"Mock SSL issue prepared for domain {request.domain}")

    def renew_ssl(self, request: RenewSSLRequest) -> ActionResponse:
        return self._response(
            action="renew_ssl",
            message=f"Mock SSL renewal prepared for certificate {request.certificate_reference}",
        )

    def report_health(self, request: ReportHealthRequest) -> ActionResponse:
        detail = "with service detail" if request.include_services else "without service detail"
        resp = self._response(action="report_health", message=f"Mock health report generated {detail}")
        resp.data = {"health_state": "online", "services": "all-healthy" if request.include_services else "summary-only"}
        return resp

    def report_metrics(self, request: ReportMetricsRequest) -> ActionResponse:
        detail = "including system metrics" if request.include_system_metrics else "excluding system metrics"
        resp = self._response(action="report_metrics", message=f"Mock metrics report generated {detail}")
        resp.data = {"cpu_usage": 32.0, "memory_usage": 48.0, "disk_usage": 55.0, "temperature": 44.0}
        return resp
