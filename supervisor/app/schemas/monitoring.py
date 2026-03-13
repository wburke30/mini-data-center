from datetime import datetime

from pydantic import BaseModel, Field

from app.models.node import NodeHealthState


class NodeMetricsPayload(BaseModel):
    cpu_usage: float = Field(ge=0, le=100)
    memory_usage: float = Field(ge=0, le=100)
    disk_usage: float = Field(ge=0, le=100)
    temperature: float | None = Field(default=None, ge=-50, le=150)
    service_health_summary: str | None = Field(default=None, max_length=2000)
    sampled_at: datetime


class MonitoringIngestRequest(BaseModel):
    node_id: int = Field(gt=0)
    health_state: NodeHealthState
    heartbeat_at: datetime
    metrics: NodeMetricsPayload


class NodeMetricRead(BaseModel):
    id: int
    node_id: int
    metric_name: str
    metric_value: float
    metric_timestamp: datetime
    service_summary: str | None

    class Config:
        from_attributes = True
