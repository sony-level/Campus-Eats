import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine, pool

# Add backend/ and auth service to sys.path
backend_dir = Path(__file__).resolve().parents[3]
auth_dir = Path(__file__).resolve().parents[1]
for p in [str(backend_dir), str(auth_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Import auth models so metadata picks them up
from app.db.base import Base
from app.models import (auth_attempt_log, auth_outbox_event,  # noqa: F401
                        device_session, guest_session, pending_auth_resumption)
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


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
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
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
