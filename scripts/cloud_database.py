"""Explicit Lakebase actions using private deployment variables and CLI auth.

Never use this wrapper for automated tests, which require local PostgreSQL.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from databricks.sdk import WorkspaceClient


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    commands = {
        "migrate": ["alembic", "upgrade", "head"],
        "check": ["alembic", "check"],
        "seed": ["backend.app.seed"],
        "probe": ["scripts.lakebase_probe"],
        "grant": ["scripts.lakebase_grants"],
    }
    parser.add_argument("action", choices=commands)
    parser.add_argument("--profile", default=os.getenv("DATABRICKS_CONFIG_PROFILE"))
    parser.add_argument(
        "--variables", type=Path, default=root / ".databricks/bundle/dev/variable-overrides.json"
    )
    args = parser.parse_args()
    if not args.variables.is_file():
        parser.error("Create private deployment overrides from deployment-variables.example.json first.")
    variables = json.loads(args.variables.read_text())
    required = ["pg_host", "pg_database", "pg_user", "endpoint_name"]
    if any(not variables.get(key) for key in required):
        parser.error("Deployment overrides are missing required Lakebase connection fields.")
    workspace = WorkspaceClient(profile=args.profile)
    user = workspace.current_user.me().user_name
    env = os.environ.copy()
    if args.profile:
        env["DATABRICKS_CONFIG_PROFILE"] = args.profile
    env.update(
        DB_MODE="lakebase",
        APP_ENV="local",
        AUTH_MODE="dev",
        PGHOST=variables["pg_host"],
        PGDATABASE=variables["pg_database"],
        PGUSER=user,
        ENDPOINT_NAME=variables["endpoint_name"],
        LAKEBASE_APP_ROLE=variables["pg_user"],
    )
    subprocess.run([sys.executable, "-m", *commands[args.action]], cwd=root, env=env, check=True)


if __name__ == "__main__":
    main()
