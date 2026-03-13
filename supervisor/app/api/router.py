from fastapi import APIRouter

from app.api.routes import (
    accounts,
    alerts,
    audit_logs,
    backups,
    deployment_jobs,
    disaster_recovery_jobs,
    dns,
    health,
    incidents,
    migration_jobs,
    monitoring,
    node_metrics,
    nodes,
    sites,
    ssl,
    ssl_certificates,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(nodes.router, prefix="/nodes", tags=["nodes"])
api_router.include_router(accounts.router, prefix="/accounts", tags=["accounts"])
api_router.include_router(backups.router, prefix="/backups", tags=["backups"])
api_router.include_router(disaster_recovery_jobs.router, prefix="/disaster-recovery-jobs", tags=["disaster_recovery_jobs"])
api_router.include_router(migration_jobs.router, prefix="/migration-jobs", tags=["migration_jobs"])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["monitoring"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
api_router.include_router(incidents.router, prefix="/incidents", tags=["incidents"])
api_router.include_router(sites.router, prefix="/sites", tags=["sites"])
api_router.include_router(ssl_certificates.router, prefix="/ssl-certificates", tags=["ssl_certificates"])
api_router.include_router(audit_logs.router, prefix="/audit-logs", tags=["audit_logs"])
api_router.include_router(node_metrics.router, prefix="/node-metrics", tags=["node_metrics"])
api_router.include_router(deployment_jobs.router, prefix="/deployment-jobs", tags=["deployment_jobs"])
api_router.include_router(ssl.router, prefix="/ssl", tags=["ssl"])
api_router.include_router(dns.router, prefix="/dns", tags=["dns"])
