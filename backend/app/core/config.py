from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    DATABASE_URL: str
    APP_NAME: str = "MedPredict X"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SESSION_HOURS: int = Field(default=8, ge=1, le=24)
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8",
        case_sensitive=False, extra="ignore",
    )

settings = Settings()
