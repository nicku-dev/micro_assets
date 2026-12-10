"""Application configuration for Microstock Engine API."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Microstock Engine"
    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'data' / 'database' / 'microstock.db').as_posix()}"
    data_dir: Path = PROJECT_ROOT / "data"
    log_level: str = "INFO"

    ai_provider: str = "none"
    ai_api_key: str | None = None
    ai_model: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_database_url(self) -> str:
        """Resolve relative sqlite paths against PROJECT_ROOT so commands work from any cwd."""
        prefix = "sqlite:///./"
        if self.database_url.startswith(prefix):
            rel_path = self.database_url[len(prefix) :]
            abs_path = (PROJECT_ROOT / rel_path).resolve()
            return f"sqlite:///{abs_path.as_posix()}"
        return self.database_url


settings = Settings()

