from logging.config import fileConfig

from alembic import context

from app.core.config import Settings
from app.core.db import Base, build_engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name)


def run_migrations() -> None:
    engine = build_engine(Settings())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
