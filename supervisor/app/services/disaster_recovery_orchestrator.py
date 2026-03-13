from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.backup import Backup, BackupCreationStatus, BackupVerificationStatus
from app.models.disaster_recovery_job import (
    DisasterRecoveryJob,
    DisasterRecoveryJobStatus,
    DisasterRecoveryRollbackStatus,
    DisasterRecoveryScenario,
)
from app.models.disaster_recovery_job_step import DisasterRecoveryJobStep, DisasterRecoveryStepStatus
from app.models.node import Node, NodeHealthState, NodeStatus
from app.models.site import Site, SiteStatus
from app.services.migration_target_selection_service import migration_target_selection_service
from app.services.node_agent_client import NodeAgentClient, node_agent_client

DR_EXECUTION_SCENARIOS = {
    DisasterRecoveryScenario.SITE_RESTORE,
    DisasterRecoveryScenario.SITE_RESTORE_ALTERNATE_NODE,
    DisasterRecoveryScenario.NODE_FAILURE_RECOVERY,
}

DR_STEPS = [
    "create_dr_job_metadata",
    "validate_recovery_inputs",
    "validate_backup_preconditions",
    "determine_target_node",
    "mark_site_recovery_state",
    "trigger_restore_site_action",
    "update_site_assignment_metadata",
    "run_recovery_verification_checkpoints",
    "mark_routing_switch_pending",
    "mark_recovery_completed",
]

RUNBOOK_ONLY_STEPS = [
    "create_dr_job_metadata",
    "validate_recovery_inputs",
    "record_runbook_metadata",
    "mark_recovery_completed",
]


@dataclass
class DisasterRecoveryContext:
    scenario: DisasterRecoveryScenario
    requested_by: str
    site_id: int | None = None
    backup_id: int | None = None
    target_node_id: int | None = None
    force_alternate_node: bool = False
    operator_notes: str | None = None


class DisasterRecoveryOrchestrator:
    def __init__(self, node_client: NodeAgentClient = node_agent_client) -> None:
        self.node_client = node_client

    def start_recovery(self, db: Session, context: DisasterRecoveryContext) -> DisasterRecoveryJob:
        site = db.get(Site, context.site_id) if context.site_id else None
        scenario = context.scenario
        if scenario == DisasterRecoveryScenario.SITE_RESTORE and context.force_alternate_node:
            scenario = DisasterRecoveryScenario.SITE_RESTORE_ALTERNATE_NODE
        job = DisasterRecoveryJob(
            scenario=scenario,
            site_id=site.id if site else None,
            account_id=site.account_id if site else None,
            source_node_id=site.node_id if site else None,
            backup_id=context.backup_id,
            status=DisasterRecoveryJobStatus.QUEUED,
            current_step=self._steps_for(scenario)[0],
            started_at=datetime.now(timezone.utc),
            operator_notes=context.operator_notes,
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        self._ensure_step_rows(db, job.id)
        return self.run_recovery(db, job.id, requested_by=context.requested_by)

    def retry_recovery(self, db: Session, job_id: int, requested_by: str) -> DisasterRecoveryJob:
        job = db.get(DisasterRecoveryJob, job_id)
        if job is None:
            raise ValueError("Disaster recovery job not found")
        if job.status not in {
            DisasterRecoveryJobStatus.FAILED,
            DisasterRecoveryJobStatus.PARTIALLY_RECOVERED,
            DisasterRecoveryJobStatus.RETRYING,
        }:
            raise ValueError("Disaster recovery job is not retryable")

        job.status = DisasterRecoveryJobStatus.RETRYING
        job.failure_details = None
        db.add(job)
        db.commit()
        return self.run_recovery(db, job.id, requested_by=requested_by)

    def abandon_recovery(self, db: Session, job_id: int, notes: str | None = None) -> DisasterRecoveryJob:
        job = db.get(DisasterRecoveryJob, job_id)
        if job is None:
            raise ValueError("Disaster recovery job not found")
        if job.status == DisasterRecoveryJobStatus.COMPLETED:
            raise ValueError("Completed disaster recovery job cannot be abandoned")
        job.status = DisasterRecoveryJobStatus.RECOVERY_ABANDONED
        job.rollback_status = DisasterRecoveryRollbackStatus.REQUIRED
        job.rollback_notes = notes or "Operator marked recovery as abandoned"
        job.completed_at = datetime.now(timezone.utc)
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def run_recovery(self, db: Session, job_id: int, requested_by: str) -> DisasterRecoveryJob:
        _ = requested_by
        job = db.get(DisasterRecoveryJob, job_id)
        if job is None:
            raise ValueError("Disaster recovery job not found")

        steps = self._steps_for(job.scenario)
        self._ensure_step_rows(db, job.id)

        job.status = DisasterRecoveryJobStatus.RUNNING
        db.add(job)
        db.commit()

        for step_name in steps:
            step = self._get_step(db, job.id, step_name)
            if step.status == DisasterRecoveryStepStatus.SUCCEEDED:
                continue
            try:
                self._mark_step_running(db, step)
                self._execute_step(db, job, step_name)
                self._mark_step_succeeded(db, step, "Step completed")
            except Exception as exc:  # noqa: BLE001
                self._mark_step_failed(db, step, str(exc))
                job.current_step = step_name
                job.failure_details = str(exc)
                if job.target_node_id and job.source_node_id and job.target_node_id != job.source_node_id:
                    site = db.get(Site, job.site_id) if job.site_id else None
                    if site and site.node_id == job.target_node_id:
                        job.status = DisasterRecoveryJobStatus.PARTIALLY_RECOVERED
                        job.rollback_status = DisasterRecoveryRollbackStatus.REQUIRED
                        job.rollback_notes = "Target metadata switched before failure; operator rollback required"
                    else:
                        job.status = DisasterRecoveryJobStatus.FAILED
                else:
                    job.status = DisasterRecoveryJobStatus.FAILED
                db.add(job)
                db.commit()
                db.refresh(job)
                return job

        job.status = DisasterRecoveryJobStatus.COMPLETED
        job.current_step = steps[-1]
        job.failure_details = None
        job.completed_at = datetime.now(timezone.utc)
        if job.rollback_status == DisasterRecoveryRollbackStatus.REQUIRED:
            job.rollback_status = DisasterRecoveryRollbackStatus.COMPLETED
            job.rollback_notes = "No rollback required after successful retry"
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def supported_scenarios(self) -> list[dict[str, str]]:
        return [
            {
                "scenario": DisasterRecoveryScenario.SITE_RESTORE.value,
                "execution_mode": "executable",
                "description": "Restore a site to same node when source node is healthy, otherwise fallback to alternate node",
            },
            {
                "scenario": DisasterRecoveryScenario.SITE_RESTORE_ALTERNATE_NODE.value,
                "execution_mode": "executable",
                "description": "Restore a site from verified backup to an alternate online node",
            },
            {
                "scenario": DisasterRecoveryScenario.NODE_FAILURE_RECOVERY.value,
                "execution_mode": "executable",
                "description": "Recover a site from source-node failure using deterministic alternate node selection",
            },
            {
                "scenario": DisasterRecoveryScenario.SUPERVISOR_FAILURE_RUNBOOK.value,
                "execution_mode": "runbook_only",
                "description": "Metadata-only runbook placeholder for Supervisor failure recovery",
            },
            {
                "scenario": DisasterRecoveryScenario.NAS_FAILURE_RUNBOOK.value,
                "execution_mode": "runbook_only",
                "description": "Metadata-only runbook placeholder for NAS failure response",
            },
        ]

    def _execute_step(self, db: Session, job: DisasterRecoveryJob, step: str) -> None:
        if step == "create_dr_job_metadata":
            return

        if step == "validate_recovery_inputs":
            if job.scenario in DR_EXECUTION_SCENARIOS and not job.site_id:
                raise ValueError("site_id is required for executable recovery scenarios")
            if job.scenario in DR_EXECUTION_SCENARIOS:
                site = db.get(Site, job.site_id)
                if site is None:
                    raise ValueError("Site not found for disaster recovery")
                if not job.account_id:
                    job.account_id = site.account_id
                if not job.source_node_id:
                    job.source_node_id = site.node_id
                db.add(job)
                db.commit()
            return

        if step == "record_runbook_metadata":
            job.verification_summary = "Runbook-only scenario recorded; no infrastructure automation executed"
            job.routing_switch_state = "not_applicable"
            db.add(job)
            db.commit()
            return

        if step == "validate_backup_preconditions":
            backup = self._resolve_backup(db, job)
            if backup.creation_status != BackupCreationStatus.COMPLETED:
                raise ValueError("Backup creation status is not completed")
            if backup.verification_status != BackupVerificationStatus.VERIFIED:
                raise ValueError("Backup verification status must be verified")
            if not backup.storage_path or not backup.checksum:
                raise ValueError("Backup metadata is incomplete for disaster recovery")
            return

        if step == "determine_target_node":
            source = db.get(Node, job.source_node_id) if job.source_node_id else None
            if source is None:
                raise ValueError("Source node not found")

            if job.scenario == DisasterRecoveryScenario.SITE_RESTORE and not self._should_use_alternate(source, False):
                job.target_node_id = source.id
            elif job.target_node_id:
                target = db.get(Node, job.target_node_id)
                if target is None or target.status != NodeStatus.ONLINE:
                    raise ValueError("Requested target node is not online")
                if target.id == source.id:
                    raise ValueError("Target node must differ from source node")
            else:
                target = migration_target_selection_service.select_target_node(db, source_node_id=source.id)
                job.target_node_id = target.id

            db.add(job)
            db.commit()
            return

        if step == "mark_site_recovery_state":
            site = db.get(Site, job.site_id)
            if site is None:
                raise ValueError("Site missing while marking recovery state")
            site.status = SiteStatus.PROVISIONING
            db.add(site)
            db.commit()
            return

        if step == "trigger_restore_site_action":
            target = db.get(Node, job.target_node_id) if job.target_node_id else None
            if target is None:
                raise ValueError("Target node not selected")
            backup = self._resolve_backup(db, job)
            result = self.node_client.restore_site(
                base_url=target.agent_base_url,
                token=get_settings().effective_supervisor_to_node_token,
                site_id=job.site_id,
                backup_reference=backup.external_reference_id or str(backup.id),
            )
            if not result.get("success"):
                raise ValueError(result.get("message", "Node agent restore failed"))
            return

        if step == "update_site_assignment_metadata":
            site = db.get(Site, job.site_id)
            if site is None:
                raise ValueError("Site missing while updating assignment")
            if job.target_node_id is None:
                raise ValueError("Target node missing while updating assignment")
            site.node_id = job.target_node_id
            db.add(site)
            db.commit()
            return

        if step == "run_recovery_verification_checkpoints":
            site = db.get(Site, job.site_id)
            if site is None:
                raise ValueError("Site not found during verification")
            if site.node_id != job.target_node_id:
                raise ValueError("Target node assignment verification failed")
            summary = [
                "restore_action=success",
                f"backup_reference={job.backup_id}",
                f"target_node_assigned={job.target_node_id}",
                "site_status=provisioning",
            ]
            job.verification_summary = "; ".join(summary)
            db.add(job)
            db.commit()
            return

        if step == "mark_routing_switch_pending":
            job.routing_switch_state = "pending"
            db.add(job)
            db.commit()
            return

        if step == "mark_recovery_completed":
            if job.scenario in DR_EXECUTION_SCENARIOS:
                site = db.get(Site, job.site_id)
                if site is None:
                    raise ValueError("Site not found while finalizing recovery")
                site.status = SiteStatus.ACTIVE
                db.add(site)
            job.routing_switch_state = "pending" if job.scenario in DR_EXECUTION_SCENARIOS else "not_applicable"
            db.add(job)
            db.commit()
            return

        raise ValueError(f"Unknown disaster recovery step: {step}")

    def _resolve_backup(self, db: Session, job: DisasterRecoveryJob) -> Backup:
        if job.backup_id:
            backup = db.get(Backup, job.backup_id)
        else:
            backup = (
                db.query(Backup)
                .filter(Backup.site_id == job.site_id)
                .order_by(Backup.id.desc())
                .first()
            )
            if backup is not None:
                job.backup_id = backup.id
                db.add(job)
                db.commit()
        if backup is None:
            raise ValueError("Verified backup is required before disaster recovery")
        return backup

    def _steps_for(self, scenario: DisasterRecoveryScenario) -> list[str]:
        return DR_STEPS if scenario in DR_EXECUTION_SCENARIOS else RUNBOOK_ONLY_STEPS

    def _should_use_alternate(self, source: Node, force_alternate: bool) -> bool:
        if force_alternate:
            return True
        return source.status != NodeStatus.ONLINE or source.health_state in {NodeHealthState.OFFLINE, NodeHealthState.UNKNOWN}

    def _ensure_step_rows(self, db: Session, job_id: int) -> None:
        job = db.get(DisasterRecoveryJob, job_id)
        if job is None:
            raise ValueError("Disaster recovery job not found")
        for step_name in self._steps_for(job.scenario):
            existing = (
                db.query(DisasterRecoveryJobStep)
                .filter(
                    DisasterRecoveryJobStep.disaster_recovery_job_id == job_id,
                    DisasterRecoveryJobStep.step_name == step_name,
                )
                .first()
            )
            if existing is None:
                db.add(DisasterRecoveryJobStep(disaster_recovery_job_id=job_id, step_name=step_name))
                db.commit()

    def _get_step(self, db: Session, job_id: int, step_name: str) -> DisasterRecoveryJobStep:
        step = (
            db.query(DisasterRecoveryJobStep)
            .filter(
                DisasterRecoveryJobStep.disaster_recovery_job_id == job_id,
                DisasterRecoveryJobStep.step_name == step_name,
            )
            .first()
        )
        if step is None:
            raise ValueError("Disaster recovery step row missing")
        return step

    def _mark_step_running(self, db: Session, step: DisasterRecoveryJobStep) -> None:
        step.status = DisasterRecoveryStepStatus.RUNNING
        step.started_at = datetime.now(timezone.utc)
        step.ended_at = None
        step.error_details = None
        db.add(step)
        db.commit()

    def _mark_step_succeeded(self, db: Session, step: DisasterRecoveryJobStep, message: str) -> None:
        step.status = DisasterRecoveryStepStatus.SUCCEEDED
        step.ended_at = datetime.now(timezone.utc)
        step.message = message
        db.add(step)
        db.commit()

    def _mark_step_failed(self, db: Session, step: DisasterRecoveryJobStep, error: str) -> None:
        step.status = DisasterRecoveryStepStatus.FAILED
        step.ended_at = datetime.now(timezone.utc)
        step.error_details = error
        step.message = "Step failed"
        db.add(step)
        db.commit()


disaster_recovery_orchestrator = DisasterRecoveryOrchestrator()
