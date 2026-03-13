import enum

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class DeploymentJobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"


class DeploymentJob(Base, TimestampMixin):
    __tablename__ = "deployment_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True, index=True)
    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.id"), nullable=True, index=True)
    status: Mapped[DeploymentJobStatus] = mapped_column(
        Enum(DeploymentJobStatus, name="deployment_job_status"),
        default=DeploymentJobStatus.QUEUED,
        nullable=False,
    )
    requested_by: Mapped[str] = mapped_column(String(120), nullable=False)
    current_step: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
