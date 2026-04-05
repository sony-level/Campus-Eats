import logging

import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from .config import DATABASE_URL, ENVIRONMENT

logger = logging.getLogger(__name__)

def _safe_creator():
    """Create a connection creator that hides credentials in error messages"""
    url = make_url(DATABASE_URL)
    def connect():
        try:
            return psycopg2.connect(
                host=url.host,
                port=url.port,
                dbname=url.database,
                user=url.username,
                password=url.password,
                **dict(url.query) if url.query else {}
            )
        except psycopg2.OperationalError:
            raise psycopg2.OperationalError(
                f"[{ENVIRONMENT}] Database connection failed. Check your database configuration."
            ) from None
    return connect

engine = create_engine(DATABASE_URL, creator=_safe_creator(), hide_parameters=True)
