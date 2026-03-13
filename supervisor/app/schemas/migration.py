from datetime import datetime

from pydantic import BaseModel

from app.models.migration_job import MigrationJobStatus, RollbackStatus
from app.models.migration_job_step import MigrationStepStatus


class MigrationStartRequest(BaseModel):
    site_id: int
    requested_by: str


class MigrationRetryRequest(BaseModel):
    requested_by: str


class MigrationRollbackRequest(BaseModel):
    notes: str | None = None


class MigrationStepRead(BaseModel):
    id: int
    migration_job_id: int
    step_name: str
    status: MigrationStepStatus
    started_at: datetime | None
    ended_at: datetime | None
    message: str | None
    error_details: str | None
    verification_details: str | None

    class Config:
        from_attributes = True


class MigrationJobRead(BaseModel):
    id: int
    source_node_id: int
    target_node_id: int | None
    account_id: int
    site_id: int
    status: MigrationJobStatus
    current_step: str | None
    failure_details: str | None
    backup_id: int | None
    backup_reference: str | None
    verification_message: str | None
    routing_switch_state: str
    rollback_status: RollbackStatus
    rollback_notes: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MigrationJobDetailRead(MigrationJobRead):
    steps: list[MigrationStepRead]
