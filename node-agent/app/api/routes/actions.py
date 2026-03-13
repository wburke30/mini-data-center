from fastapi import APIRouter, Depends, Request

from app.core.security import supervisor_ip_allowlist_guard, verify_supervisor_token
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
from app.services.interfaces import NodeActionExecutor
from app.services.node_actions import get_executor


def _ip_guard(request: Request) -> None:
    supervisor_ip_allowlist_guard()(request)


router = APIRouter(dependencies=[Depends(verify_supervisor_token), Depends(_ip_guard)])


@router.post("/deploy-site", response_model=ActionResponse)
def deploy_site(payload: DeploySiteRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.deploy_site(payload)


@router.post("/remove-site", response_model=ActionResponse)
def remove_site(payload: RemoveSiteRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.remove_site(payload)


@router.post("/create-database", response_model=ActionResponse)
def create_database(payload: CreateDatabaseRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.create_database(payload)


@router.post("/backup-site", response_model=BackupActionResponse)
def backup_site(payload: BackupSiteRequest, executor: NodeActionExecutor = Depends(get_executor)) -> BackupActionResponse:
    return executor.backup_site(payload)


@router.post("/restore-site", response_model=ActionResponse)
def restore_site(payload: RestoreSiteRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.restore_site(payload)


@router.post("/issue-ssl", response_model=ActionResponse)
def issue_ssl(payload: IssueSSLRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.issue_ssl(payload)


@router.post("/renew-ssl", response_model=ActionResponse)
def renew_ssl(payload: RenewSSLRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.renew_ssl(payload)


@router.post("/report-health", response_model=ActionResponse)
def report_health(payload: ReportHealthRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.report_health(payload)


@router.post("/report-metrics", response_model=ActionResponse)
def report_metrics(payload: ReportMetricsRequest, executor: NodeActionExecutor = Depends(get_executor)) -> ActionResponse:
    return executor.report_metrics(payload)
