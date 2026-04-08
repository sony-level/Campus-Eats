import os
import sys
from pathlib import Path

from pydantic_settings import BaseSettings

# Add backend/ to sys.path for shared imports
backend_dir = os.getenv("BACKEND_DIR") or str(Path(__file__).resolve().parents[4])
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from shared.db.config import ENVIRONMENT


class ServiceRoute:
    """Defines a downstream service route."""
    def __init__(self, name: str, base_url: str, prefix: str): 
        self.name = name
        self.base_url = base_url
        self.prefix = prefix


class Settings(BaseSettings):
    APP_NAME: str = "campus-eats-gateway"
    APP_ENV: str = ENVIRONMENT
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    # Supabase JWT verification
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_JWT_SECRET: str = os.getenv("SUPABASE_JWT_SECRET", "")

    # Downstream services
    AUTH_SERVICE_URL: str = os.getenv("AUTH_SERVICE_URL", "http://localhost:8080")
    USER_SERVICE_URL: str = os.getenv("USER_SERVICE_URL", "http://localhost:8080")

    # CORS
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

    model_config = {"extra": "ignore"}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def service_routes(self) -> list[ServiceRoute]:
        return [
            ServiceRoute("auth", self.AUTH_SERVICE_URL, "/v1/auth"),
            ServiceRoute("user", self.USER_SERVICE_URL, "/v1/users"),
            ServiceRoute("user-internal", self.USER_SERVICE_URL, "/v1/internal"),
        ]


settings = Settings()
