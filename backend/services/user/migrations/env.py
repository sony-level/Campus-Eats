import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine, pool

# Add backend/ and user service to sys.path
backend_dir = Path(__file__).resolve().parents[3]
user_dir = Path(__file__).resolve().parents[1]
for p in [str(backend_dir), str(user_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Import user models so metadata picks them up
from app.db.base import Base
from app.models import user_preference, user_profile  # noqa: F401
# Reuse shared DB config
from shared.db.config import DATABASE_URL

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def render_item(type_, obj, autogen_context):
    """Render custom types as native PostgreSQL types in migrations."""
    if type_ == "type":
        module = getattr(obj, "__class__", None) and obj.__class__.__module__
        if module and "app.models.types" in module:
            cls_name = obj.__class__.__name__
            if cls_name == "UUID":
                autogen_context.imports.add("from sqlalchemy.dialects.postgresql import UUID")
                return "UUID(as_uuid=True)"
            if cls_name == "JSONB":
                autogen_context.imports.add("from sqlalchemy.dialects.postgresql import JSONB")
                return "JSONB()"
    return False


# Each service uses its own version table to avoid conflicts in shared DB
VERSION_TABLE = "alembic_version_user"

# Only manage tables owned by this service
USER_SERVICE_TABLES = {"user_profiles", "user_preferences"}


def include_name(name, type_, parent_names):
    """Filter: only include user service tables in autogenerate."""
    if type_ == "table":
        return name in USER_SERVICE_TABLES
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table=VERSION_TABLE,
        include_name=include_name,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(DATABASE_URL, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_item=render_item,
            version_table=VERSION_TABLE,
            include_name=include_name,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
