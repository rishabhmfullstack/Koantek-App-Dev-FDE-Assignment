import certifi
from sqlalchemy import create_engine, event, URL
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from .config import settings


class Base(DeclarativeBase):
    pass


def make_engine():
    url = settings.database_url
    args = {}
    if settings.db_mode == "lakebase":
        url = URL.create(
            "postgresql+psycopg",
            username=settings.pguser,
            host=settings.pghost,
            database=settings.pgdatabase,
            port=5432,
        )
        args = {"sslmode": "verify-full", "sslrootcert": certifi.where(), "connect_timeout": 15}
    engine = create_engine(
        url,
        connect_args=args,
        pool_pre_ping=True,
        pool_recycle=2700,
        pool_size=5,
        max_overflow=5,
        hide_parameters=True,
    )
    if settings.db_mode == "lakebase":
        from databricks.sdk import WorkspaceClient

        client = WorkspaceClient()

        @event.listens_for(engine, "do_connect")
        def credentials(dialect, conn_rec, cargs, cparams):
            # Executed on every new physical connection, including recycled connections.
            cparams["password"] = client.postgres.generate_database_credential(
                endpoint=settings.endpoint_name
            ).token

    return engine


engine = make_engine()
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
