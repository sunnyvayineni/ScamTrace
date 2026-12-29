from alembic import context
from sqlalchemy import create_engine

from app import models  # noqa: F401  (registers the tables)
from app.db import Base, url

target = context.config.get_main_option("sqlalchemy.url") or url

with create_engine(target).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=target.startswith("sqlite"), compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
