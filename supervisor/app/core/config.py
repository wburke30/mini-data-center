from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="Mini Data Center Supervisor")
    app_version: str = Field(default="0.7.0")
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")
    api_v1_prefix: str = Field(default="/api/v1")
    database_url: str = Field(default="postgresql+psycopg://supervisor:supervisor@localhost:5432/supervisor")

    # Secrets (service-to-service, scoped)
    supervisor_to_node_token: str = Field(default="change-me-supervisor-to-node")
    node_agent_api_token: str | None = Field(default=None)
    supervisor_to_node_next_token: str | None = Field(default=None)
    node_to_supervisor_monitoring_token: str = Field(default="change-me-node-to-supervisor-monitoring")
    monitoring_auth_token: str | None = Field(default=None)
    node_to_supervisor_monitoring_next_token: str | None = Field(default=None)
    internal_api_token: str = Field(default="change-me-internal-api")
    internal_api_next_token: str | None = Field(default=None)

    nas_path_prefix: str = Field(default="nas://mini-dc-backups")

    heartbeat_timeout_seconds: int = Field(default=120)
    cpu_warning_threshold: float = Field(default=80.0)
    cpu_critical_threshold: float = Field(default=90.0)
    memory_warning_threshold: float = Field(default=80.0)
    memory_critical_threshold: float = Field(default=90.0)
    disk_warning_threshold: float = Field(default=85.0)
    disk_critical_threshold: float = Field(default=95.0)
    ssl_expiry_warning_days: int = Field(default=14)

    trusted_proxy_cidrs: str | None = Field(default=None)


    @property
    def effective_supervisor_to_node_token(self) -> str:
        return self.node_agent_api_token or self.supervisor_to_node_token

    @property
    def effective_monitoring_token(self) -> str:
        return self.monitoring_auth_token or self.node_to_supervisor_monitoring_token

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
