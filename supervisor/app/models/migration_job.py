import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class MigrationJobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class RollbackStatus(str, enum.Enum):
    NOT_REQUIRED = "not_required"
    REQUIRED = "required"
    COMPLETED = "completed"


class MigrationJob(Base, TimestampMixin):
    __tablename__ = "migration_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    source_node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"), nullable=False, index=True)
    target_node_id: Mapped[int | None] = mapped_column(ForeignKey("nodes.id"), nullable=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False, index=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False, index=True)

    status: Mapped[MigrationJobStatus] = mapped_column(
        Enum(MigrationJobStatus, name="migration_job_status"),
        default=MigrationJobStatus.QUEUED,
        nullable=False,
    )
    current_step: Mapped[str | None] = mapped_column(String(120), nullable=True)
    failure_details: Mapped[str | None] = mapped_column(Text, nullable=True)

    backup_id: Mapped[int | None] = mapped_column(ForeignKey("backups.id"), nullable=True, index=True)
    backup_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    verification_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    routing_switch_state: Mapped[str] = mapped_column(String(64), default="not_pending", nullable=False)

    rollback_status: Mapped[RollbackStatus] = mapped_column(
        Enum(RollbackStatus, name="migration_rollback_status"),
        default=RollbackStatus.NOT_REQUIRED,
        nullable=False,
    )
    rollback_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
