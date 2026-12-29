import os

from alembic import context
from sqlalchemy import create_engine, pool

if context.is_offline_mode():
    raise RuntimeError("Use online migrations: SQL revisions execute against PostgreSQL.")

url = os.environ["DSA_DATABASE_URL"]
engine = create_engine(url, poolclass=pool.NullPool)
with engine.connect() as connection:
    context.configure(
        connection=connection,
        version_table_schema="public",
        transactional_ddl=True,
        transaction_per_migration=True,
    )
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
