# Shared Database Layer — Campus-Eats

## Overview

The `shared/db/` module centralizes **all database configuration and connection logic** for PostgreSQL.   
Each microservice (auth, user, api-gateway…) imports from this module instead of duplicating logic.

```
backend/
├── .env                  # Production credentials (Supabase cloud)
├── .env.test             # Test credentials (VPS PostgreSQL)
├── .env.example          # Template of required variables
├── shared/
│   └── db/
│       ├── __init__.py   # Public exports (guards SQLAlchemy if not installed)
│       ├── config.py     # Loads .env + builds DATABASE_URL
│       ├── base.py       # SQLAlchemy DeclarativeBase
│       ├── engine.py     # SQLAlchemy engine with credential masking
│       └── session.py    # SessionLocal + get_db() dependency
└── services/
    ├── auth/             # Auth service — imports shared.db.config
    ├── api-gateway/      # API Gateway — imports shared.db.config (no SQLAlchemy)
    └── user/             # User service — imports shared.db
```
 
---

## File Architecture

### `config.py` — Environment Loading

```python
# Determines the environment: test | production
ENVIRONMENT = os.getenv("ENVIRONMENT", "test")

# Loads the correct .env file
#   test       → backend/.env.test
#   production → backend/.env
load_dotenv(dotenv_path=env_path, override=True)

# Builds DATABASE_URL
#   production → postgresql+psycopg2://user:pass@host:port/db?sslmode=require
#   test       → uses DATABASE_URL from env or builds from individual variables
```

**Exports**: `DATABASE_URL`, `ENVIRONMENT`

### `base.py` — Declarative Base

```python
from sqlalchemy.orm import declarative_base
Base = declarative_base()
```

Each service that defines its own models **must use its own Base** (not the shared one).  
The shared Base is reserved for potential shared models.

### `engine.py` — SQLAlchemy Engine

- Creates the engine with `creator=_safe_creator()` to **mask credentials** in error messages
- Uses `hide_parameters=True`
- Requires `psycopg2`

### `session.py` — Session Factory

- `SessionLocal`: sessionmaker bound to the shared engine
- `get_db()`: FastAPI dependency (yield pattern)

### `__init__.py` — Guarded Imports

```python
from .config import DATABASE_URL, ENVIRONMENT           # ← Always available

try:
    from .base import Base                               # ← Requires SQLAlchemy
    from .engine import engine
    from .session import SessionLocal, get_db
except ImportError:
    Base = engine = SessionLocal = get_db = None         # ← api-gateway doesn't have SQLAlchemy
```

---

## Environment Variables

| Variable       | Description                | Example                                 |
| -------------- | -------------------------- | --------------------------------------- |
| `ENVIRONMENT`  | `test` or `production`     | `test`                                  |
| `user`         | PostgreSQL user            | `XXXX`                                  |
| `password`     | DB password                | `XXXX`                                  |
| `host`         | DB host                    | `XXXX`                                  |
| `port`         | DB port                    | `XXXX`                                  |
| `dbname`       | Database name              | `XXXX`                                  |
| `DATABASE_URL` | _(optional)_ Full override | `postgresql://XXXX:XXXX@XXXX:XXXX/XXXX` |

### `.env` Files

| File        | Environment  | Target                  |
| ----------- | ------------ | ----------------------- |
| `.env`      | `production` | Supabase Cloud (pooler) |
| `.env.test` | `test`       | VPS PostgreSQL          |

> **Security**: `.env` and `.env.test` are listed in `.gitignore`. Never commit them.  
> Jenkins uses `credentialsId` to inject these files in CI.

---

## Connecting by Environment

### Test (default)

```bash
# Automatically loads backend/.env.test
python -m uvicorn app.main:app --port 8001
```

```
DATABASE_URL = postgresql://XXXX:XXXX@XXXX:XXXX/XXXX
```

### Production

```bash
# Set ENVIRONMENT=production to load backend/.env
ENVIRONMENT=production python -m uvicorn app.main:app --port 8001
```

```
DATABASE_URL = postgresql+psycopg2://XXXX:XXXX@XXXX:XXXX/XXXX?sslmode=require
```

---

## How a Service Uses shared/db

### Service with DB Access (e.g. auth)

```python
# services/auth/app/core/config.py
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parents[4]
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from shared.db.config import DATABASE_URL, ENVIRONMENT

class Settings(BaseSettings):
    DATABASE_URL: str = DATABASE_URL
    APP_ENV: str = ENVIRONMENT
    ...
```

```python
# services/auth/app/db/session.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from ..core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
```

### Service without DB Access (e.g. api-gateway)

```python
# services/api-gateway/app/core/config.py
from shared.db.config import ENVIRONMENT   # ← Only config is imported, not SQLAlchemy
```

The guard in `__init__.py` prevents crashes if SQLAlchemy is not installed.

---

## Migrations with Alembic

### Structure

```
services/auth/
├── alembic.ini
└── migrations/
    ├── env.py              # Configures Alembic to use shared.db.config
    ├── script.py.mako
    └── versions/
        └── 14d0d8a3ef1e_create_auth_support_tables.py
```

### `env.py` — Key Points

1. **Adds `backend/` to `sys.path`** to access `shared.db.config`
2. **Imports all models** so `Base.metadata` knows about them (autogenerate)
3. **`render_item()`** converts portable types (`app.models.types.UUID/JSONB`) to native PostgreSQL types (`UUID(as_uuid=True)`, `JSONB()`)
4. **Uses `DATABASE_URL`** from `shared.db.config` (respects `ENVIRONMENT`)

### Common Commands

```bash
cd backend/services/auth

# --- TEST Environment (default) ---

# Check current migration state
source venv/bin/activate && alembic current

# Apply pending migrations
source venv/bin/activate && alembic upgrade head

# Generate a new migration (after modifying a model)
source venv/bin/activate && alembic revision --autogenerate -m "description_of_change"

# View migration history
source venv/bin/activate && alembic history

# Roll back one migration
source venv/bin/activate && alembic downgrade -1

# --- PRODUCTION Environment (Supabase cloud) ---

# Apply migrations to Supabase production
ENVIRONMENT=production alembic upgrade head

# Check state on production
ENVIRONMENT=production alembic current

# Roll back on production (⚠️ dangerous)
ENVIRONMENT=production alembic downgrade -1
```

### Migration Workflow

```
1. Modify a SQLAlchemy model (e.g. add a column)
     ↓
2. Generate the migration:
     alembic revision --autogenerate -m "add_column_x_to_table_y"
     ↓
3. Review the generated file in migrations/versions/
     (fix if necessary, e.g. custom types → native PG types)
     ↓
4. Apply to TEST:
     alembic upgrade head
     ↓
5. Test the service
     ↓
6. Apply to PRODUCTION:
     ENVIRONMENT=production alembic upgrade head
```

### Current Auth Tables

| Table                      | Description                                     |
| -------------------------- | ----------------------------------------------- |
| `guest_sessions`           | Guest sessions (token, device, expiration)      |
| `auth_attempt_logs`        | Authentication attempt logs                     |
| `device_sessions`          | Per-user connected device tracking              |
| `pending_auth_resumptions` | Actions pending resumption after authentication |
| `auth_outbox_events`       | Outgoing events (outbox pattern)                |
| `alembic_version`          | Internal Alembic tracking (do not modify)       |

### Portable Types

Auth models use portable types (`app/models/types.py`):

| Portable Type | PostgreSQL     | SQLite (tests)           |
| ------------- | -------------- | ------------------------ |
| `types.UUID`  | Native `UUID`  | `CHAR(36)`               |
| `types.JSONB` | Native `JSONB` | `TEXT` (serialized JSON) |

This allows running **65 unit tests with SQLite** while using native PostgreSQL types in production.

---

## Databases

### Test — VPS PostgreSQL

```
Host : XXXX
Port : XXXX
DB   : XXXX
User : XXXX
```

### Production — Supabase Cloud

```
Host : XXXX
Port : XXXX (pooler PgBouncer)
DB   : XXXX
User : XXXX
SSL  : require
```

> **Note**: Supabase manages its own `auth` schema (`auth.users`, `auth.sessions`…).  
> Our support tables live in the `public` schema and do not interfere with Supabase Auth.

---

## Adding a New Service

To have a new service use shared/db:

1. **In the service's `config.py`**:

   ```python
   import sys
   from pathlib import Path

   backend_dir = Path(__file__).resolve().parents[4]  # adjust based on depth
   if str(backend_dir) not in sys.path:
       sys.path.insert(0, str(backend_dir))

   from shared.db.config import DATABASE_URL, ENVIRONMENT
   ```

2. **If the service has its own models**: create a local `Base` + dedicated Alembic setup
3. **If the service doesn't need DB** (like api-gateway): import only `ENVIRONMENT`
4. **Add to Jenkinsfile**: deps, unit tests, integration tests  

---

## Troubleshooting

| Problem                                             | Solution                                                         |
| --------------------------------------------------- | ---------------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'shared'`     | Ensure `backend/` is in `sys.path`                               |
| `ModuleNotFoundError: No module named 'sqlalchemy'` | Install SQLAlchemy or only use `shared.db.config`                |
| `OperationalError: connection refused`              | Check host/port in `.env` or `.env.test`                         |
| `alembic: Target database is not up to date`        | Run `alembic upgrade head`                                       |
| Empty migration (only `pass`)                       | Tables already exist — drop + re-autogenerate                    |
| `app.models.types.UUID` in migration                | `render_item()` in `env.py` must convert to `UUID(as_uuid=True)` |
