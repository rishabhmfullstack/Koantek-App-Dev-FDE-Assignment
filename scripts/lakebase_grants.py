"""Grant the app principal DML on application tables using the database owner."""

import os
from sqlalchemy import text
from backend.app.config import settings
from backend.app.database import engine

if settings.db_mode != "lakebase":
    raise SystemExit("Lakebase mode required")
role = os.environ.get("LAKEBASE_APP_ROLE")
if not role:
    raise SystemExit("Set LAKEBASE_APP_ROLE or run scripts/cloud_database.py grant")
with engine.begin() as connection:
    if not connection.scalar(
        text("SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=:role)"), {"role": role}
    ):
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS databricks_auth"))
        connection.execute(text("SELECT databricks_create_role(:role, 'SERVICE_PRINCIPAL')"), {"role": role})
    quoted = engine.dialect.identifier_preparer.quote(role)
    connection.execute(text(f"GRANT USAGE ON SCHEMA public TO {quoted}"))
    tables = "consultants, skills, consultant_skills, projects, project_members, project_skills, collaboration_requests, request_skills, request_activity"
    connection.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {tables} TO {quoted}"))
print("App OAuth role verified; schema usage and application-table DML granted.")
