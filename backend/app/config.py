from functools import cached_property
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # SQLite keeps local development free of setup. Use MySQL in production.
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'hamnawa.db').as_posix()}"
    upload_dir: Path = BACKEND_DIR / "storage"
    allowed_origins: str = "http://localhost:5173"
    retention_hours: int = 24
    max_upload_mb: int = 20
    max_pages: int = 200
    processing_timeout_seconds: int = 60
    azure_speech_key: str = ""
    azure_speech_region: str = ""

    @cached_property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def speech_cache_dir(self) -> Path:
        return self.upload_dir / "speech-cache"
