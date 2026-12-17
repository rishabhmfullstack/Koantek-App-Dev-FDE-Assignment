"""Run explicitly with an authenticated workspace and DB_MODE=lakebase.

Only reads connection metadata and migration state; never prints credentials.
"""

from sqlalchemy import text
from backend.app.config import settings
from backend.app.database import engine

if settings.db_mode != "lakebase":
    raise SystemExit("This probe requires DB_MODE=lakebase; local PostgreSQL is not Lakebase verification.")
with engine.connect() as connection:
    assert connection.scalar(text("SELECT 1")) == 1
    revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
    consultants = connection.scalar(text("SELECT count(*) FROM consultants"))
    print({"lakebase_connected": True, "migration_revision": revision, "consultants": consultants})
