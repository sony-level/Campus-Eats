import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .middleware.auth import JWTAuthMiddleware
from .middleware.rate_limit import RateLimitMiddleware
from .routes.proxy import router as proxy_router, _client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(settings.APP_NAME)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Gateway starting — env={settings.APP_ENV}")
    logger.info(f"  Auth service  → {settings.AUTH_SERVICE_URL}")
    logger.info(f"  User service  → {settings.USER_SERVICE_URL}")
    yield
    # Cleanup: close proxy HTTP client
    from .routes.proxy import _client
    if _client and not _client.is_closed:
        await _client.aclose()
    logger.info("Gateway shut down")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# --- Middleware stack (order matters: last added = first executed) ---

# 1. CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining"],
)

# 2. Rate limiting
app.add_middleware(RateLimitMiddleware, max_requests=settings.RATE_LIMIT_PER_MINUTE)

# 3. JWT auth
app.add_middleware(JWTAuthMiddleware)

# --- Routes ---
app.include_router(proxy_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "env": settings.APP_ENV,
        "upstreams": {svc.name: svc.base_url for svc in settings.service_routes},
    }
