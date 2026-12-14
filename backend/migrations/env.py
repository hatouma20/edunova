from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401  (enregistre les tables)
from app.core.config import Settings
from app.core.db import Base, build_engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def run_migrations() -> None:
    url = context.config.attributes.get("database_url")
    engine = build_engine(Settings(database_url=url) if url else Settings())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
