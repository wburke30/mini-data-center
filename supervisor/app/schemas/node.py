from datetime import datetime

from pydantic import BaseModel

from app.models.node import NodeHealthState, NodeStatus
from app.schemas.common import TimestampedResponse


class NodeCreate(BaseModel):
    name: str
    hostname: str
    ip_address: str
    status: NodeStatus = NodeStatus.OFFLINE
    agent_base_url: str = "http://localhost:8100"


class NodeUpdate(BaseModel):
    name: str | None = None
    hostname: str | None = None
    ip_address: str | None = None
    status: NodeStatus | None = None
    health_state: NodeHealthState | None = None
    agent_base_url: str | None = None


class NodeRead(TimestampedResponse):
    name: str
    hostname: str
    ip_address: str
    status: NodeStatus
    health_state: NodeHealthState
    last_seen_at: datetime | None
    last_heartbeat_at: datetime | None
    agent_base_url: str
