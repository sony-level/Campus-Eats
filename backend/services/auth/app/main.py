from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api.routes import email, google, guest, phone, session
from .core.config import settings
from .core.logging import logger
from .db.base import Base
from .db.session import engine
# Import all models so Base.metadata knows about them
from .models import (auth_attempt_log, auth_outbox_event,  # noqa: F401
                     device_session, guest_session, pending_auth_resumption)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all auth tables on startup."""
    logger.info(f"Creating auth tables in {settings.APP_ENV} database...")
    Base.metadata.create_all(bind=engine)
    logger.info("Auth tables ready.")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Register all routes under /v1/auth
app.include_router(guest.router, prefix="/v1/auth")
app.include_router(phone.router, prefix="/v1/auth")
app.include_router(google.router, prefix="/v1/auth")
app.include_router(email.router, prefix="/v1/auth")
app.include_router(session.router, prefix="/v1/auth")


@app.get("/health")
def health_check():
    return {"status": "ok", "service": settings.APP_NAME}


logger.info(f"{settings.APP_NAME} starting in {settings.APP_ENV} mode")
