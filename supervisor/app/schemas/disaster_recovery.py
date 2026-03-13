from datetime import datetime

from pydantic import BaseModel, Field

from app.models.disaster_recovery_job import (
    DisasterRecoveryJobStatus,
    DisasterRecoveryRollbackStatus,
    DisasterRecoveryScenario,
)
from app.models.disaster_recovery_job_step import DisasterRecoveryStepStatus


class DisasterRecoveryStartRequest(BaseModel):
    scenario: DisasterRecoveryScenario
    requested_by: str = Field(min_length=1, max_length=120)
    site_id: int | None = Field(default=None, gt=0)
    backup_id: int | None = Field(default=None, gt=0)
    target_node_id: int | None = Field(default=None, gt=0)
    force_alternate_node: bool = False
    operator_notes: str | None = Field(default=None, max_length=2000)


class DisasterRecoveryRetryRequest(BaseModel):
    requested_by: str = Field(min_length=1, max_length=120)


class DisasterRecoveryAbandonRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=2000)


class DisasterRecoveryStepRead(BaseModel):
    id: int
    disaster_recovery_job_id: int
    step_name: str
    status: DisasterRecoveryStepStatus
    started_at: datetime | None
    ended_at: datetime | None
    message: str | None
    error_details: str | None
    verification_details: str | None

    class Config:
        from_attributes = True


class DisasterRecoveryJobRead(BaseModel):
    id: int
    scenario: DisasterRecoveryScenario
    site_id: int | None
    account_id: int | None
    source_node_id: int | None
    target_node_id: int | None
    backup_id: int | None
    status: DisasterRecoveryJobStatus
    current_step: str | None
    failure_details: str | None
    verification_summary: str | None
    routing_switch_state: str
    rollback_status: DisasterRecoveryRollbackStatus
    rollback_notes: str | None
    operator_notes: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DisasterRecoveryJobDetailRead(DisasterRecoveryJobRead):
    steps: list[DisasterRecoveryStepRead]


class DisasterRecoveryScenarioRead(BaseModel):
    scenario: DisasterRecoveryScenario
    execution_mode: str
    description: str
