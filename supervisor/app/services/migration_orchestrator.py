from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.backup import Backup, BackupCreationStatus, BackupVerificationStatus, BackupType
from app.models.migration_job import MigrationJob, MigrationJobStatus, RollbackStatus
from app.models.migration_job_step import MigrationJobStep, MigrationStepStatus
from app.models.node import Node
from app.models.site import Site, SiteStatus
from app.services.backup_orchestrator import backup_orchestrator
from app.services.migration_target_selection_service import migration_target_selection_service
from app.services.node_agent_client import NodeAgentClient, node_agent_client

MIGRATION_STEPS = [
    "create_migration_job_metadata",
    "validate_source_state",
    "select_target_node",
    "mark_site_migration_preparing",
    "trigger_source_backup",
    "verify_backup_preconditions",
    "trigger_target_restore_placeholder",
    "update_site_assignment_to_target",
    "run_verification_checkpoints",
    "mark_routing_switch_pending",
    "mark_migration_completed",
]


@dataclass
class MigrationContext:
    site_id: int
    requested_by: str


class MigrationOrchestrator:
    def __init__(self, node_client: NodeAgentClient = node_agent_client) -> None:
        self.node_client = node_client

    def start_migration(self, db: Session, context: MigrationContext) -> MigrationJob:
        site = db.get(Site, context.site_id)
        if site is None:
            raise ValueError("Site not found")

        job = MigrationJob(
            source_node_id=site.node_id,
            account_id=site.account_id,
            site_id=site.id,
            status=MigrationJobStatus.QUEUED,
            current_step=MIGRATION_STEPS[0],
            started_at=datetime.now(timezone.utc),
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        self._ensure_step_rows(db, job.id)
        return self.run_migration(db, job.id)

    def retry_migration(self, db: Session, job_id: int, requested_by: str) -> MigrationJob:
        _ = requested_by
        job = db.get(MigrationJob, job_id)
        if job is None:
            raise ValueError("Migration job not found")
        if job.status not in {MigrationJobStatus.FAILED, MigrationJobStatus.RETRYING, MigrationJobStatus.RUNNING}:
            raise ValueError("Migration job is not retryable")

        job.status = MigrationJobStatus.RETRYING
        job.failure_details = None
        db.add(job)
        db.commit()
        return self.run_migration(db, job.id)

    def mark_rollback(self, db: Session, job_id: int, notes: str | None) -> MigrationJob:
        job = db.get(MigrationJob, job_id)
        if job is None:
            raise ValueError("Migration job not found")
        site = db.get(Site, job.site_id)
        if site is None:
            raise ValueError("Site not found")

        site.node_id = job.source_node_id
        site.status = SiteStatus.FAILED
        job.rollback_status = RollbackStatus.COMPLETED
        job.rollback_notes = notes or "Metadata rollback completed"
        job.status = MigrationJobStatus.ROLLED_BACK
        job.completed_at = datetime.now(timezone.utc)
        db.add(site)
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def run_migration(self, db: Session, job_id: int) -> MigrationJob:
        job = db.get(MigrationJob, job_id)
        if job is None:
            raise ValueError("Migration job not found")

        self._ensure_step_rows(db, job.id)
        job.status = MigrationJobStatus.RUNNING
        db.add(job)
        db.commit()

        for step in MIGRATION_STEPS:
            step_row = self._get_step_row(db, job.id, step)
            if step_row.status == MigrationStepStatus.SUCCEEDED:
                continue
            try:
                self._mark_step_running(db, step_row)
                self._execute_step(db, job, step)
                self._mark_step_succeeded(db, step_row, "Step completed")
            except Exception as exc:  # noqa: BLE001
                self._mark_step_failed(db, step_row, str(exc))
                job.status = MigrationJobStatus.FAILED
                job.current_step = step
                job.failure_details = str(exc)
                if job.target_node_id and job.target_node_id != job.source_node_id:
                    job.rollback_status = RollbackStatus.REQUIRED
                    job.rollback_notes = "Target assignment attempted; rollback may be needed"
                else:
                    job.rollback_status = RollbackStatus.NOT_REQUIRED
                db.add(job)
                db.commit()
                return job

        job.status = MigrationJobStatus.COMPLETED
        job.current_step = MIGRATION_STEPS[-1]
        job.completed_at = datetime.now(timezone.utc)
        job.rollback_status = RollbackStatus.NOT_REQUIRED
        job.failure_details = None
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def _execute_step(self, db: Session, job: MigrationJob, step: str) -> None:
        site = db.get(Site, job.site_id)
        if site is None:
            raise ValueError("Site not found")

        if step == "create_migration_job_metadata":
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "validate_source_state":
            source = db.get(Node, job.source_node_id)
            if source is None:
                raise ValueError("Source node missing")
            if site.node_id != source.id:
                raise ValueError("Source node no longer authoritative for site")
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "select_target_node":
            target = migration_target_selection_service.select_target_node(db, source_node_id=job.source_node_id)
            job.target_node_id = target.id
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "mark_site_migration_preparing":
            site.status = SiteStatus.PROVISIONING
            job.current_step = step
            db.add(site)
            db.add(job)
            db.commit()
            return

        if step == "trigger_source_backup":
            backup = backup_orchestrator.start_backup(
                db,
                site_id=site.id,
                backup_type=BackupType.FULL,
                requested_by="migration",
            )
            job.backup_id = backup.id
            job.backup_reference = backup.external_reference_id or str(backup.id)
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "verify_backup_preconditions":
            if not job.backup_id:
                raise ValueError("Migration backup precondition missing")
            backup = db.get(Backup, job.backup_id)
            if backup is None:
                raise ValueError("Backup metadata missing")
            backup = backup_orchestrator.verify_backup_metadata(db, backup.id, "Migration precondition check")
            if backup.creation_status != BackupCreationStatus.COMPLETED:
                raise ValueError("Backup creation not completed")
            if backup.verification_status != BackupVerificationStatus.VERIFIED:
                raise ValueError("Backup verification precondition failed")
            job.verification_message = "Backup preconditions verified"
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "trigger_target_restore_placeholder":
            if not job.target_node_id:
                raise ValueError("Target node missing")
            target = db.get(Node, job.target_node_id)
            if target is None:
                raise ValueError("Target node metadata missing")
            result = self.node_client.restore_site(
                base_url=target.agent_base_url,
                token=get_settings().effective_supervisor_to_node_token,
                site_id=site.id,
                backup_reference=job.backup_reference or f"backup-{job.backup_id}",
            )
            if not result.get("success"):
                raise ValueError("Target restore placeholder failed")
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "update_site_assignment_to_target":
            if not job.target_node_id:
                raise ValueError("No target node selected")
            site.node_id = job.target_node_id
            job.current_step = step
            db.add(site)
            db.add(job)
            db.commit()
            return

        if step == "run_verification_checkpoints":
            if site.node_id != job.target_node_id:
                raise ValueError("Site target assignment verification failed")
            if not job.backup_reference:
                raise ValueError("Backup reference missing after migration")
            job.verification_message = "Target restore completed and metadata checkpoints passed"
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "mark_routing_switch_pending":
            job.routing_switch_state = "pending"
            job.current_step = step
            db.add(job)
            db.commit()
            return

        if step == "mark_migration_completed":
            site.status = SiteStatus.ACTIVE
            job.routing_switch_state = "pending"
            job.current_step = step
            db.add(site)
            db.add(job)
            db.commit()
            return

        raise ValueError(f"Unknown migration step: {step}")

    def _ensure_step_rows(self, db: Session, job_id: int) -> None:
        for step_name in MIGRATION_STEPS:
            existing = (
                db.query(MigrationJobStep)
                .filter(MigrationJobStep.migration_job_id == job_id, MigrationJobStep.step_name == step_name)
                .first()
            )
            if existing is None:
                db.add(
                    MigrationJobStep(
                        migration_job_id=job_id,
                        step_name=step_name,
                        status=MigrationStepStatus.PENDING,
                    )
                )
        db.commit()

    def _get_step_row(self, db: Session, job_id: int, step_name: str) -> MigrationJobStep:
        step = (
            db.query(MigrationJobStep)
            .filter(MigrationJobStep.migration_job_id == job_id, MigrationJobStep.step_name == step_name)
            .first()
        )
        if step is None:
            raise ValueError("Migration step row missing")
        return step

    def _mark_step_running(self, db: Session, step: MigrationJobStep) -> None:
        step.status = MigrationStepStatus.RUNNING
        step.started_at = datetime.now(timezone.utc)
        step.ended_at = None
        step.error_details = None
        db.add(step)
        db.commit()

    def _mark_step_succeeded(self, db: Session, step: MigrationJobStep, message: str) -> None:
        step.status = MigrationStepStatus.SUCCEEDED
        step.ended_at = datetime.now(timezone.utc)
        step.message = message
        db.add(step)
        db.commit()

    def _mark_step_failed(self, db: Session, step: MigrationJobStep, error: str) -> None:
        step.status = MigrationStepStatus.FAILED
        step.ended_at = datetime.now(timezone.utc)
        step.error_details = error
        step.message = "Step failed"
        db.add(step)
        db.commit()


migration_orchestrator = MigrationOrchestrator()
