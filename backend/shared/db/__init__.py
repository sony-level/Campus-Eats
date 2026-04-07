from .config import DATABASE_URL, ENVIRONMENT

try:
    from .base import Base
    from .engine import engine
    from .session import SessionLocal, get_db
except (ImportError, ValueError):
    # ImportError: SQLAlchemy not installed (e.g. in api-gateway)
    # ValueError: DATABASE_URL has invalid components (e.g. port=None in CI)
    Base = None
    engine = None
    SessionLocal = None
    get_db = None
