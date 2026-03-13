from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="Mini Data Center Node Agent")
    app_version: str = Field(default="0.3.0")
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")
    api_v1_prefix: str = Field(default="/api/v1")

    node_id: str = Field(default="node-1")
    node_name: str = Field(default="node-1.local")

    supervisor_to_node_token: str = Field(default="change-me-supervisor-to-node")
    supervisor_api_token: str | None = Field(default=None)
    supervisor_to_node_next_token: str | None = Field(default=None)
    auth_header_name: str = Field(default="X-Supervisor-Token")

    nas_path_prefix: str = Field(default="nas://mini-dc-backups")
    trusted_supervisor_cidrs: str | None = Field(default=None)


    @property
    def effective_supervisor_token(self) -> str:
        return self.supervisor_api_token or self.supervisor_to_node_token

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
