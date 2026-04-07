import os
import sys
from pathlib import Path

from pydantic_settings import BaseSettings

# Add backend/ to sys.path so we can import shared.db
# In Docker, /app is the backend/ directory
if os.getenv("BACKEND_DIR"):
    backend_dir = Path(os.getenv("BACKEND_DIR"))
else:
    # Local development: go up 4 levels from app/core/config.py
    backend_dir = Path(__file__).resolve().parents[4]

if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Reuse shared DB config (handles .env / .env.test loading + DATABASE_URL)
from shared.db.config import DATABASE_URL, ENVIRONMENT


class Settings(BaseSettings):
    """Auth service configuration loaded from environment variables."""

    APP_NAME: str = "campus-eats-auth"
    APP_ENV: str = ENVIRONMENT
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8001
    DATABASE_URL: str = DATABASE_URL
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_REDIRECT_URL: str = os.getenv("SUPABASE_REDIRECT_URL", "http://localhost:8001/v1/auth/callback")
    USER_SERVICE_BASE_URL: str = os.getenv("USER_SERVICE_BASE_URL", "http://localhost:8002")
    ACCESS_TOKEN_AUDIENCE: str = ""
    LOG_LEVEL: str = "INFO"
    GUEST_SESSION_TTL_HOURS: int = 72
    PENDING_ACTION_TTL_HOURS: int = 24

    model_config = {"extra": "ignore"}


settings = Settings()
