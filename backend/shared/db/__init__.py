from .config import DATABASE_URL, ENVIRONMENT

try:
    from .base import Base
    from .engine import engine
    from .session import SessionLocal, get_db
except ImportError:
    # SQLAlchemy not installed (e.g. in api-gateway) — only config is available
    Base = None
    engine = None
    SessionLocal = None
    get_db = None
