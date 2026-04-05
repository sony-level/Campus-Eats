import logging
import os
from pathlib import Path

from dotenv import load_dotenv

# Configure logging to hide sensitive information
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Determine environment: test | production
ENVIRONMENT = os.getenv("ENVIRONMENT", "test")

# Load the correct .env file based on environment
backend_dir = Path(__file__).resolve().parents[2]

if ENVIRONMENT == "test":
    env_path = backend_dir / ".env.test"
else:
    env_path = backend_dir / ".env"

load_dotenv(dotenv_path=env_path, override=True)

# Re-read ENVIRONMENT after loading .env (in case it's defined there)
ENVIRONMENT = os.getenv("ENVIRONMENT", "test")

USER = os.getenv("user")
PASSWORD = os.getenv("password")
HOST = os.getenv("host")
PORT = os.getenv("port")
DBNAME = os.getenv("dbname")

# Build DATABASE_URL based on environment
if ENVIRONMENT == "production":
    DATABASE_URL = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}?sslmode=require"
else:
    # Use DATABASE_URL from .env.test if specified, otherwise build from env vars
    direct_db_url = os.getenv("DATABASE_URL")
    if direct_db_url:
        DATABASE_URL = direct_db_url
    else:
        DATABASE_URL = f"postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DBNAME}"

# Log safe information only (hide credentials)
if HOST:
    safe_host = HOST[:8] + "***" if len(HOST) > 8 else "***"
    safe_db_url = f"postgresql://***:***@{safe_host}:{PORT}/{DBNAME}"
    logger.info(f"Database configured for {ENVIRONMENT} environment: {safe_db_url}")
else:
    logger.warning(f"Database HOST not set for {ENVIRONMENT} environment. Check your .env file.")
