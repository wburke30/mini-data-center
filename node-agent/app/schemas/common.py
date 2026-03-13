from pydantic import BaseModel, ConfigDict, Field


class ActionBaseRequest(BaseModel):
    request_id: str | None = Field(default=None, description="Optional idempotency-friendly caller request identifier.", max_length=128)


class ActionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    success: bool
    action: str
    node_id: str
    message: str
    operation_id: str | None = Field(default=None, max_length=128)
    deployment_id: str | None = Field(default=None, max_length=128)
    backup_id: str | None = Field(default=None, max_length=128)
    data: dict | None = None


class BackupActionResponse(ActionResponse):
    checksum: str | None = Field(default=None, max_length=128)
    storage_path: str | None = Field(default=None, max_length=512)
    size_bytes: int | None = Field(default=None, ge=1)
    external_reference_id: str | None = Field(default=None, max_length=255)
