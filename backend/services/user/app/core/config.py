import os
import sys
from pathlib import Path

from pydantic_settings import BaseSettings

# Add backend/ to sys.path so we can import shared.db
if os.getenv("BACKEND_DIR"):
    backend_dir = Path(os.getenv("BACKEND_DIR"))
else:
    # Local development: go up 4 levels from app/core/config.py
    backend_dir = Path(__file__).resolve().parents[4]

if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from shared.db.config import DATABASE_URL, ENVIRONMENT


class Settings(BaseSettings):
    """User service configuration loaded from environment variables."""

    APP_NAME: str = "campus-eats-user"
    APP_ENV: str = ENVIRONMENT
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8002
    DATABASE_URL: str = DATABASE_URL
    LOG_LEVEL: str = "INFO"
    INTERNAL_API_KEY: str = os.getenv("INTERNAL_API_KEY", "")

    model_config = {"extra": "ignore"}


settings = Settings()
