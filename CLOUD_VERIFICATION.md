# Databricks verification summary

Recorded on 2026-12-17 against an authenticated Databricks workspace. Workspace URLs, user emails, service principal IDs, database endpoint names and raw logs are intentionally kept out of this public document. Retrieve your deployment URL with `databricks apps get YOUR_APP_NAME --profile YOUR_PROFILE`.

## Checks executed successfully

- Verified local OAuth authentication and the signed-in workspace identity.
- Provisioned a Lakebase Autoscaling project, production branch and primary endpoint.
- Applied both Alembic revisions, checked schema drift, seeded six fictional consultants and verified actual database connectivity.
- Verified the app OAuth role and granted schema usage and application-table DML.
- Passed strict authenticated bundle validation, bound the app to the bundle and deployed it.
- Passed the app readiness check and switched traffic to the deployment.
- Passed eight live HTTP checks: health, readiness, Swagger, SPA routing, verified current user, dashboard, recommendations and expected API 404.
- Passed live profile updates, engagement technologies, discovery, matching order/self-exclusion, request creation, forbidden acceptance and authorized cancellation.
- Used Chromium to load the live dashboard/directory and refresh a nested route.
- Replaced the application process through redeployment and verified that the profile marker, engagement and request history persisted in Lakebase. Restored the original summary.
- Final deployment security scan reported no findings.

The final local regression run passed 103 backend tests with 97.10% coverage, 12 frontend tests and seven browser scenarios. The remaining checks are listed below.

## Deployment fixes discovered during verification

The bundled database driver needed an explicit certifi CA bundle; full TLS hostname verification remains enabled. The runtime needed an explicit trusted workspace URL. Databricks Apps filtered the compiled frontend from the initial source tree, so `scripts/package_app.py` now creates a minimal runtime tree with the build and without development ignore files. Missing frontend assets fail deployed startup.

## Repeating checks for your deployment

Create private overrides from `deployment-variables.example.json`, authenticate your chosen CLI profile, then run from the repository root:

```bash
export DATABRICKS_CONFIG_PROFILE=YOUR_PROFILE
databricks current-user me
databricks bundle validate -t dev --strict
.venv/bin/python scripts/cloud_database.py check
.venv/bin/python scripts/cloud_database.py probe
.venv/bin/python scripts/cloud_smoke.py --app YOUR_APP_NAME
```

`cloud_smoke.py` performs read-only checks and derives the app URL from the SDK; it does not require a saved account-specific API response. Tokens remain in memory and its output contains only check paths, statuses and pass/fail results.

## Private evidence and remaining checks

Raw evidence and screenshots remain under the ignored `artifacts/` directory. One-off browser/mutation scripts are archived under ignored `.local/verification/`; they are not application or deployment dependencies. Automated tests continue to use guarded, isolated local PostgreSQL.

Acceptance/completion by two distinct real workspace users, full-hour token-expiry/idle recovery, hosted GitHub Actions and optional analytics have not been executed. 
