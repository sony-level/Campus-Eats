from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api.routes import internal, me, preferences, public
from .core.config import settings
from .core.logging import logger
from .db.base import Base
from .db.session import engine
# Import all models so Base.metadata knows about them
from .models import user_preference, user_profile  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all user tables on startup."""
    logger.info(f"Creating user tables in {settings.APP_ENV} database...")
    Base.metadata.create_all(bind=engine)
    logger.info("User tables ready.")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Authenticated routes under /v1/users
app.include_router(me.router, prefix="/v1/users")
app.include_router(preferences.router, prefix="/v1/users")

# Public routes under /v1/users
app.include_router(public.router, prefix="/v1/users")

# Internal routes under /v1
app.include_router(internal.router, prefix="/v1")


@app.get("/health")
def health_check():
    return {"status": "ok", "service": settings.APP_NAME}


logger.info(f"{settings.APP_NAME} starting in {settings.APP_ENV} mode")
