from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "AI-SIT Platform"
    app_version: str = "0.1.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/ai_sit"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str | None = None
    celery_result_backend: str | None = None
    celery_task_always_eager: bool = False
    celery_task_eager_propagates: bool = False
    artifacts_root: Path = Field(default=BACKEND_DIR / "artifacts")
    log_level: str = "INFO"
    platform_name: str = "Kunpeng 920"
    os_name: str = "openEuler"
    default_sensor_temp_warning_c: float = 85.0
    default_sensor_temp_critical_c: float = 95.0
    rule_engine_version: str = "rule-engine.v1"
    command_timeout_sec: int = 3600
    collector_stop_timeout_sec: int = 5
    task_retry_countdown_sec: int = 3
    max_task_retries: int = 1
    enable_llm_analysis: bool = False
    llm_provider: str = "mock"
    llm_model: str = "mock-llm-v1"
    openai_api_key: str | None = None

    model_config = SettingsConfigDict(
        env_file=(ROOT_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def broker_url(self) -> str:
        return self.celery_broker_url or self.redis_url

    @property
    def result_backend(self) -> str:
        return self.celery_result_backend or self.redis_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.artifacts_root = settings.artifacts_root.resolve()
    settings.artifacts_root.mkdir(parents=True, exist_ok=True)
    return settings
