import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class BackupType(str, enum.Enum):
    FULL = "full"
    INCREMENTAL = "incremental"


class BackupCreationStatus(str, enum.Enum):
    REQUESTED = "requested"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class BackupVerificationStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"


class RestoreTestStatus(str, enum.Enum):
    PENDING = "pending"
    NOT_SCHEDULED = "not_scheduled"
    PASSED = "passed"
    FAILED = "failed"


class Backup(TimestampMixin, Base):
    __tablename__ = "backups"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True, index=True)
    site_id: Mapped[int | None] = mapped_column(ForeignKey("sites.id"), nullable=True, index=True)
    source_node_id: Mapped[int | None] = mapped_column(ForeignKey("nodes.id"), nullable=True, index=True)

    backup_type: Mapped[BackupType] = mapped_column(
        Enum(BackupType, name="backup_type"), default=BackupType.FULL, nullable=False
    )
    creation_status: Mapped[BackupCreationStatus] = mapped_column(
        Enum(BackupCreationStatus, name="backup_creation_status"),
        default=BackupCreationStatus.REQUESTED,
        nullable=False,
    )
    verification_status: Mapped[BackupVerificationStatus] = mapped_column(
        Enum(BackupVerificationStatus, name="backup_verification_status"),
        default=BackupVerificationStatus.PENDING,
        nullable=False,
    )
    restore_test_status: Mapped[RestoreTestStatus] = mapped_column(
        Enum(RestoreTestStatus, name="restore_test_status"),
        default=RestoreTestStatus.PENDING,
        nullable=False,
    )

    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    storage_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    verification_message: Mapped[str | None] = mapped_column(String(512), nullable=True)
    external_reference_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(nullable=True)

    initiated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
