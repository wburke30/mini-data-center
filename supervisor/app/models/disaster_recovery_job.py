import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class DisasterRecoveryScenario(str, enum.Enum):
    SITE_RESTORE = "site_restore"
    SITE_RESTORE_ALTERNATE_NODE = "site_restore_alternate_node"
    NODE_FAILURE_RECOVERY = "node_failure_recovery"
    SUPERVISOR_FAILURE_RUNBOOK = "supervisor_failure_runbook"
    NAS_FAILURE_RUNBOOK = "nas_failure_runbook"


class DisasterRecoveryJobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIALLY_RECOVERED = "partially_recovered"
    ROLLED_BACK = "rolled_back"
    RECOVERY_ABANDONED = "recovery_abandoned"


class DisasterRecoveryRollbackStatus(str, enum.Enum):
    NOT_REQUIRED = "not_required"
    REQUIRED = "required"
    COMPLETED = "completed"


class DisasterRecoveryJob(Base, TimestampMixin):
    __tablename__ = "disaster_recovery_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    scenario: Mapped[DisasterRecoveryScenario] = mapped_column(
        Enum(DisasterRecoveryScenario, name="dr_scenario"), nullable=False
    )

    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.id"), nullable=True, index=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True, index=True)
    source_node_id: Mapped[int | None] = mapped_column(ForeignKey("nodes.id"), nullable=True, index=True)
    target_node_id: Mapped[int | None] = mapped_column(ForeignKey("nodes.id"), nullable=True, index=True)
    backup_id: Mapped[int | None] = mapped_column(ForeignKey("backups.id"), nullable=True, index=True)

    status: Mapped[DisasterRecoveryJobStatus] = mapped_column(
        Enum(DisasterRecoveryJobStatus, name="dr_job_status"),
        default=DisasterRecoveryJobStatus.QUEUED,
        nullable=False,
    )
    current_step: Mapped[str | None] = mapped_column(String(120), nullable=True)
    failure_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    routing_switch_state: Mapped[str] = mapped_column(String(64), default="not_pending", nullable=False)

    rollback_status: Mapped[DisasterRecoveryRollbackStatus] = mapped_column(
        Enum(DisasterRecoveryRollbackStatus, name="dr_rollback_status"),
        default=DisasterRecoveryRollbackStatus.NOT_REQUIRED,
        nullable=False,
    )
    rollback_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    operator_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
