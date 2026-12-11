
import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

from app.core.config import settings
from app.db.database import Base
from app.models import Customer, Transaction, TransactionItem


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


target_metadata = Base.metadata


# Require an explicit database target.
target = os.getenv("ALEMBIC_TARGET", "").lower()

if target == "test":
    database_url = settings.TEST_DATABASE_URL

    if not database_url:
        raise RuntimeError("TEST_DATABASE_URL is not configured")

elif target == "production":
    database_url = settings.DATABASE_URL

else:
    raise RuntimeError(
        "Set ALEMBIC_TARGET to either 'test' or 'production'"
    )


config.set_main_option(
    "sqlalchemy.url",
    database_url.replace("%", "%%")
)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
