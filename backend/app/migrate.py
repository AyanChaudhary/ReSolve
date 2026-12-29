import os

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine

if __name__ == "__main__":
    engine = create_engine(os.environ["DSA_DATABASE_URL"])
    with engine.begin() as connection:
        # Hold a separate transaction for the full multi-revision upgrade.
        if not connection.exec_driver_sql(
            "select pg_try_advisory_xact_lock(643378247)"
        ).scalar_one():
            raise RuntimeError("Migration already running")
        command.upgrade(Config("backend/alembic.ini"), "head")
        connection.exec_driver_sql("GRANT SELECT ON public.alembic_version TO dsa_api")
