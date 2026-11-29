"""Application configuration and settings loader."""
import os
from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
IS_VERCEL = bool(os.environ.get("VERCEL"))

class Settings(BaseSettings):
    # App Paths
    BASE_DIR: Path = BASE_DIR
    DATA_DIR: Path = BASE_DIR / "data"
    FRONTEND_DIR: Path = BASE_DIR / "frontend"
    STORAGE_DIR: Path = Path("/tmp") if IS_VERCEL else (BASE_DIR / "storage")
    DB_DIR: Path = Path("/tmp") if IS_VERCEL else (BASE_DIR / "storage" / "db")
    
    # Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash-lite"

    # Server
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    ENVIRONMENT: str = "production" if IS_VERCEL else "development"
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_PATH: str = "/tmp/praanvayu.db" if IS_VERCEL else str(BASE_DIR / "storage" / "db" / "praanvayu.db")

    @model_validator(mode="after")
    def force_vercel_settings(self):
        if bool(os.environ.get("VERCEL")):
            self.DATABASE_PATH = "/tmp/praanvayu.db"
            self.DB_DIR = Path("/tmp")
            self.STORAGE_DIR = Path("/tmp")
            self.ENVIRONMENT = "production"
        return self

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

# Ensure database directory exists
if not IS_VERCEL:
    settings.DB_DIR.mkdir(parents=True, exist_ok=True)
