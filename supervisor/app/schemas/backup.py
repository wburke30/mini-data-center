from datetime import datetime

from pydantic import BaseModel

from app.models.backup import (
    BackupCreationStatus,
    BackupType,
    BackupVerificationStatus,
    RestoreTestStatus,
)
from app.schemas.common import TimestampedResponse


class BackupStartRequest(BaseModel):
    site_id: int
    backup_type: BackupType = BackupType.FULL
    requested_by: str
    idempotency_key: str | None = None


class BackupVerifyRequest(BaseModel):
    verification_message: str | None = None


class BackupRead(TimestampedResponse):
    account_id: int | None
    site_id: int | None
    source_node_id: int | None
    backup_type: BackupType
    creation_status: BackupCreationStatus
    verification_status: BackupVerificationStatus
    restore_test_status: RestoreTestStatus
    checksum: str | None
    storage_path: str | None
    verification_message: str | None
    external_reference_id: str | None
    size_bytes: int | None
    initiated_at: datetime | None
    completed_at: datetime | None
