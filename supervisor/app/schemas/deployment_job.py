from datetime import datetime

from pydantic import BaseModel

from app.models.deployment_job import DeploymentJobStatus
from app.models.deployment_job_step import DeploymentStepStatus


class ProvisioningStartRequest(BaseModel):
    account_name: str
    contact_email: str
    domain: str
    requested_by: str
    idempotency_key: str | None = None


class ProvisioningRetryRequest(BaseModel):
    requested_by: str


class DeploymentJobStepRead(BaseModel):
    id: int
    job_id: int
    step_name: str
    status: DeploymentStepStatus
    started_at: datetime | None
    ended_at: datetime | None
    message: str | None
    error_details: str | None
    attempt: int

    class Config:
        from_attributes = True


class DeploymentJobRead(BaseModel):
    id: int
    account_id: int | None
    site_id: int | None
    status: DeploymentJobStatus
    requested_by: str
    current_step: str | None
    last_error: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DeploymentJobDetailRead(DeploymentJobRead):
    steps: list[DeploymentJobStepRead]
