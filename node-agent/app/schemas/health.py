from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    node_id: str
