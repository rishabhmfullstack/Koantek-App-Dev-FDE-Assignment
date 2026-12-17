"""Read-only smoke checks using the operator's authenticated Databricks profile.

Access tokens stay in process memory. Output contains only check names and
statuses; it does not include account details, response bodies, or credentials.
"""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlparse

import httpx
from databricks.sdk import WorkspaceClient


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default=os.getenv("DATABRICKS_CONFIG_PROFILE"))
    parser.add_argument("--app", default=os.getenv("BUNDLE_VAR_app_name"))
    args = parser.parse_args()
    variables = Path(".databricks/bundle/dev/variable-overrides.json")
    app_name = args.app
    if not app_name and variables.is_file():
        app_name = json.loads(variables.read_text()).get("app_name")
    app_name = app_name or "koantek-matchmaker-dev"
    workspace = WorkspaceClient(profile=args.profile)
    app = workspace.apps.get(app_name)
    if not app.url or urlparse(app.url).scheme != "https":
        raise SystemExit("The selected app does not have an HTTPS URL.")
    expected_user = workspace.current_user.me().user_name
    results = []
    with httpx.Client(
        base_url=app.url, headers=workspace.config.authenticate(), timeout=60, follow_redirects=False
    ) as http:
        for path in [
            "/health",
            "/ready",
            "/docs",
            "/consultants",
            "/api/v1/me",
            "/api/v1/dashboard/summary",
            "/api/v1/recommendations",
            "/api/v1/missing",
        ]:
            response = http.get(path)
            passed = response.status_code == (404 if path == "/api/v1/missing" else 200)
            if path == "/api/v1/me" and passed:
                passed = response.json()["email"].lower() == expected_user.lower()
            result = {"path": path, "status": response.status_code, "passed": passed}
            results.append(result)
            print(json.dumps(result), flush=True)
    if not all(r["passed"] for r in results):
        raise SystemExit("One or more live checks failed.")


if __name__ == "__main__":
    main()
