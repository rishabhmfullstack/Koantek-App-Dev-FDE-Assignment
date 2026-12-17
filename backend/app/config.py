import os
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: Literal["local", "test", "databricks"] = "local"
    auth_mode: Literal["dev", "databricks"] = "dev"
    db_mode: Literal["postgres", "lakebase"] = "postgres"
    database_url: str = "postgresql+psycopg://koantek:local-only@localhost:5434/koantek"
    cors_origins: list[str] = ["http://localhost:5173"]
    pghost: str = ""
    pgdatabase: str = "databricks_postgres"
    pguser: str = ""
    endpoint_name: str = ""

    @model_validator(mode="after")
    def secure(self):
        if (
            self.app_env == "databricks"
            or os.getenv("DATABRICKS_APP_NAME")
            or os.getenv("DATABRICKS_CLIENT_ID")
        ) and self.auth_mode != "databricks":
            raise ValueError("Development authentication is forbidden in the Apps runtime")
        if self.app_env == "databricks" and self.db_mode != "lakebase":
            raise ValueError("Databricks deployments require Lakebase")
        if self.db_mode == "lakebase" and not all([self.pghost, self.pguser, self.endpoint_name]):
            raise ValueError("Lakebase requires PGHOST, PGUSER and ENDPOINT_NAME")
        return self


settings = Settings()
