import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DisasterRecoveryStepStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class DisasterRecoveryJobStep(Base):
    __tablename__ = "disaster_recovery_job_steps"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    disaster_recovery_job_id: Mapped[int] = mapped_column(
        ForeignKey("disaster_recovery_jobs.id"), nullable=False, index=True
    )
    step_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[DisasterRecoveryStepStatus] = mapped_column(
        Enum(DisasterRecoveryStepStatus, name="dr_step_status"),
        default=DisasterRecoveryStepStatus.PENDING,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
