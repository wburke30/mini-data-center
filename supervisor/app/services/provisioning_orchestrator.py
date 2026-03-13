from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.account import Account, AccountStatus
from app.models.deployment_job import DeploymentJob, DeploymentJobStatus
from app.models.deployment_job_step import DeploymentJobStep, DeploymentStepStatus
from app.models.node import Node
from app.models.site import Site, SiteMetaStatus, SiteStatus
from app.services.node_agent_client import NodeAgentClient, node_agent_client
from app.services.node_selection_service import node_selection_service

PROVISIONING_STEPS = [
    "create_account_metadata",
    "assign_node",
    "create_filesystem",
    "create_database",
    "deploy_site_runtime_placeholder",
    "configure_site_metadata_state",
    "mark_dns_pending",
    "mark_ssl_pending",
    "enable_monitoring_pending",
    "enable_backups_pending",
    "activate_site_metadata_state",
]


@dataclass
class ProvisioningContext:
    account_name: str
    contact_email: str
    domain: str
    requested_by: str


class ProvisioningOrchestrator:
    def __init__(self, agent_client: NodeAgentClient = node_agent_client) -> None:
        self.agent_client = agent_client

    def start_job(self, db: Session, context: ProvisioningContext) -> DeploymentJob:
        job = DeploymentJob(requested_by=context.requested_by, status=DeploymentJobStatus.QUEUED)
        db.add(job)
        db.commit()
        db.refresh(job)
        self._ensure_step_rows(db, job.id)
        return self.run_job(db, job.id, context)

    def retry_job(self, db: Session, job_id: int, requested_by: str) -> DeploymentJob:
        job = db.get(DeploymentJob, job_id)
        if not job:
            raise ValueError("Deployment job not found")
        if job.status not in {DeploymentJobStatus.FAILED, DeploymentJobStatus.RETRYING, DeploymentJobStatus.RUNNING}:
            raise ValueError("Job is not retryable")
        job.status = DeploymentJobStatus.RETRYING
        job.requested_by = requested_by
        db.add(job)
        db.commit()
        account = db.get(Account, job.account_id) if job.account_id else None
        site = db.get(Site, job.site_id) if job.site_id else None
        context = ProvisioningContext(
            account_name=account.name if account else "unknown",
            contact_email=account.contact_email if account else "unknown@example.com",
            domain=site.domain if site else "unknown.local",
            requested_by=requested_by,
        )
        return self.run_job(db, job.id, context)

    def run_job(self, db: Session, job_id: int, context: ProvisioningContext) -> DeploymentJob:
        job = db.get(DeploymentJob, job_id)
        if not job:
            raise ValueError("Deployment job not found")

        self._ensure_step_rows(db, job.id)
        job.status = DeploymentJobStatus.RUNNING
        db.add(job)
        db.commit()

        for step in PROVISIONING_STEPS:
            step_row = self._get_step_row(db, job.id, step)
            if step_row.status == DeploymentStepStatus.SUCCEEDED:
                continue
            try:
                self._mark_step_running(db, step_row)
                self._execute_step(db, job, context, step)
                self._mark_step_succeeded(db, step_row, "Step completed")
            except Exception as exc:  # noqa: BLE001
                self._mark_step_failed(db, step_row, str(exc))
                job.status = DeploymentJobStatus.FAILED
                job.current_step = step
                job.last_error = str(exc)
                db.add(job)
                db.commit()
                return job

        job.status = DeploymentJobStatus.COMPLETED
        job.current_step = PROVISIONING_STEPS[-1]
        job.last_error = None
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def _execute_step(self, db: Session, job: DeploymentJob, context: ProvisioningContext, step: str) -> None:
        settings = get_settings()

        if step == "create_account_metadata":
            account = db.query(Account).filter(Account.name == context.account_name).first()
            if account is None:
                account = Account(
                    name=context.account_name,
                    contact_email=context.contact_email,
                    status=AccountStatus.ACTIVE,
                )
                db.add(account)
                db.commit()
                db.refresh(account)
            job.account_id = account.id
            db.add(job)
            db.commit()
            return

        if step == "assign_node":
            node = node_selection_service.select_node(db)
            site = db.get(Site, job.site_id) if job.site_id else None
            if site is None:
                site = Site(
                    account_id=job.account_id,
                    node_id=node.id,
                    domain=context.domain,
                    status=SiteStatus.PROVISIONING,
                    dns_status=SiteMetaStatus.PENDING,
                    ssl_status=SiteMetaStatus.PENDING,
                    monitoring_status=SiteMetaStatus.PENDING,
                    backups_status=SiteMetaStatus.PENDING,
                )
                db.add(site)
                db.commit()
                db.refresh(site)
                job.site_id = site.id
                db.add(job)
                db.commit()
            elif site.node_id != node.id:
                site.node_id = node.id
                db.add(site)
                db.commit()
            return

        site = db.get(Site, job.site_id)
        if site is None:
            raise ValueError("Site metadata missing during provisioning")
        node = db.get(Node, site.node_id)
        if node is None:
            raise ValueError("Assigned node not found")

        if step == "create_filesystem":
            result = self.agent_client.prepare_filesystem(
                base_url=node.agent_base_url,
                token=settings.effective_supervisor_to_node_token,
                site_id=site.id,
                domain=site.domain,
            )
            if not result.get("success"):
                raise ValueError("Node agent filesystem preparation failed")
            return

        if step == "create_database":
            result = self.agent_client.create_database(
                base_url=node.agent_base_url,
                token=settings.effective_supervisor_to_node_token,
                site_id=site.id,
                db_name=f"site_{site.id}",
            )
            if not result.get("success"):
                raise ValueError("Node agent database creation failed")
            return

        if step == "deploy_site_runtime_placeholder":
            result = self.agent_client.deploy_site(
                base_url=node.agent_base_url,
                token=settings.effective_supervisor_to_node_token,
                account_id=site.account_id,
                site_id=site.id,
                domain=site.domain,
            )
            if not result.get("success"):
                raise ValueError("Node agent runtime deploy failed")
            return

        if step == "configure_site_metadata_state":
            site.status = SiteStatus.PROVISIONING
            db.add(site)
            db.commit()
            return

        if step == "mark_dns_pending":
            site.dns_status = SiteMetaStatus.PENDING
            db.add(site)
            db.commit()
            return

        if step == "mark_ssl_pending":
            site.ssl_status = SiteMetaStatus.PENDING
            db.add(site)
            db.commit()
            return

        if step == "enable_monitoring_pending":
            site.monitoring_status = SiteMetaStatus.PENDING
            db.add(site)
            db.commit()
            return

        if step == "enable_backups_pending":
            site.backups_status = SiteMetaStatus.PENDING
            db.add(site)
            db.commit()
            return

        if step == "activate_site_metadata_state":
            site.status = SiteStatus.ACTIVE
            db.add(site)
            db.commit()
            return

        raise ValueError(f"Unknown provisioning step: {step}")

    def _ensure_step_rows(self, db: Session, job_id: int) -> None:
        for index, step_name in enumerate(PROVISIONING_STEPS, start=1):
            existing = (
                db.query(DeploymentJobStep)
                .filter(DeploymentJobStep.job_id == job_id, DeploymentJobStep.step_name == step_name)
                .first()
            )
            if existing is None:
                db.add(
                    DeploymentJobStep(
                        job_id=job_id,
                        step_name=step_name,
                        status=DeploymentStepStatus.PENDING,
                        attempt=1,
                    )
                )
        db.commit()

    def _get_step_row(self, db: Session, job_id: int, step_name: str) -> DeploymentJobStep:
        row = (
            db.query(DeploymentJobStep)
            .filter(DeploymentJobStep.job_id == job_id, DeploymentJobStep.step_name == step_name)
            .first()
        )
        if row is None:
            raise ValueError(f"Step row missing: {step_name}")
        return row

    def _mark_step_running(self, db: Session, step: DeploymentJobStep) -> None:
        step.status = DeploymentStepStatus.RUNNING
        step.started_at = datetime.now(timezone.utc)
        step.ended_at = None
        step.error_details = None
        db.add(step)
        db.commit()

    def _mark_step_succeeded(self, db: Session, step: DeploymentJobStep, message: str) -> None:
        step.status = DeploymentStepStatus.SUCCEEDED
        step.message = message
        step.ended_at = datetime.now(timezone.utc)
        db.add(step)
        db.commit()

    def _mark_step_failed(self, db: Session, step: DeploymentJobStep, error: str) -> None:
        step.status = DeploymentStepStatus.FAILED
        step.error_details = error
        step.message = "Step failed"
        step.ended_at = datetime.now(timezone.utc)
        step.attempt += 1
        db.add(step)
        db.commit()


provisioning_orchestrator = ProvisioningOrchestrator()
