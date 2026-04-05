import pytest
from shared.db.config import DATABASE_URL
from shared.db.engine import engine
from shared.db.session import SessionLocal
from sqlalchemy import text


def test_database_url_is_set():
    """Test that DATABASE_URL is properly configured"""
    assert DATABASE_URL is not None
    assert "postgresql" in DATABASE_URL
    
    # Check environment-specific configuration
    import os
    env = os.getenv("ENVIRONMENT", "test")
    if env == "production":
        # Production should use a remote database (not localhost)
        assert "localhost" not in DATABASE_URL
        assert "@" in DATABASE_URL  # Should have connection credentials
        print(f"[OK] Production DB configured (credentials hidden)")
    else:
        # Test environment can use local database
        assert "@" in DATABASE_URL  # Should have connection credentials
        print(f"[OK] Test DB configured (credentials hidden)")


def test_engine_connection():
    """Test that SQLAlchemy engine can connect to database"""
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1
        print("[OK] Database connection successful")


def test_database_version():
    """Test that PostgreSQL version is accessible"""
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version()"))
        version = result.fetchone()[0]
        assert "PostgreSQL" in version
        print("[OK] PostgreSQL version check successful")


def test_session_lifecycle():
    """Test that session opens and closes properly"""
    session = SessionLocal()
    try:
        result = session.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1
        print("[OK] Session lifecycle test successful")
    finally:
        session.close()


def test_get_db_generator():
    """Test the get_db dependency injection generator"""
    from shared.db.session import get_db
    
    db_gen = get_db()
    db = next(db_gen)
    try:
        result = db.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1
        print("[OK] Dependency injection test successful")
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass
