# Databricks deployment

## Verification boundary and official references

Checked 2026-12-17 using current official docs and CLI **1.31.0**. DEFAULT authentication is verified. The target Lakebase project is provisioned, migrated, seeded and connected using OAuth/TLS; strict bundle validation, app deployment, real-user identity, single-user workflows and browser rendering passed. Evidence and remaining acceptance checks: [CLOUD_VERIFICATION.md](CLOUD_VERIFICATION.md).

[Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) currently list up to three Apps, each stopping after 24 hours, and one Lakebase project with scale-to-zero. Free Edition is non-commercial and quota limited; target account/region capability still needs inspection. [Apps runtime](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/app-runtime) documents command/env/readiness fields. [Authorization](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/auth) documents application credentials and forwarded user tokens. [Lakebase Apps connection](https://docs.databricks.com/aws/en/oltp/projects/tutorial-databricks-apps-autoscaling) documents OAuth role creation and fresh credentials. [Bundle resources](https://docs.databricks.com/aws/en/dev-tools/bundles/resources) documents Apps and Autoscaling `postgres` bindings.

## 1. Workspace and CLI (requires your account)

Create/sign into [Databricks Free Edition](https://www.databricks.com/learn/free-edition). Confirm Apps and Lakebase Postgres appear in the app switcher and fair-use quota remains available. Copy the workspace HTTPS URL.

Install CLI using the official [installation instructions](https://docs.databricks.com/aws/en/dev-tools/cli/install). Use CLI 1.31.0 or a later version whose schema supports `app.resources.postgres` and app configuration.

```bash
databricks version
databricks auth login --host https://YOUR_WORKSPACE --profile koantek-dev
databricks current-user me --profile koantek-dev
```

Never paste credentials into source, chat, frontend environment, or logs. Use an authenticated CLI profile locally and automatically injected app service principal credentials in Apps.

## 2. Provision Lakebase and obtain identifiers (manual account action)

Use Lakebase Postgres → create a project (or reuse the existing Free Edition project). Use its production branch, wait for compute, create/select `databricks_postgres`. From Connect → Parameters only, copy hostname and database. From Computes → Get ID copy full endpoint resource name. Copy branch resource name and database resource name/ID. The database binding needs the full resource path, not just the SQL database name.

This bundle references an existing Autoscaling database rather than creating a new project. The current CLI can define Postgres projects/branches/endpoints/roles; using existing resources deliberately avoids consuming/duplicating the single Free Edition project. No legacy Provisioned `database_instance` is substituted.

## 3. Build, configure variables, and create the app

For a private configuration file, create `.databricks/bundle/dev/`, copy `deployment-variables.example.json` to `variable-overrides.json` there, and replace every placeholder. This file is ignored. Alternatively, set the environment variables below; the trusted `workspace_host` is required and has no personal default.

```bash
npm ci --prefix frontend
npm run build --prefix frontend
python scripts/package_app.py
export DATABRICKS_CONFIG_PROFILE=koantek-dev
export BUNDLE_VAR_workspace_host='https://YOUR_WORKSPACE.cloud.databricks.com'
export BUNDLE_VAR_app_name=koantek-matchmaker-dev
export BUNDLE_VAR_pg_host='YOUR_LAKEBASE_HOST'
export BUNDLE_VAR_pg_database=databricks_postgres
export BUNDLE_VAR_endpoint_name='projects/PROJECT/branches/BRANCH/endpoints/ENDPOINT'
export BUNDLE_VAR_branch_name='projects/PROJECT/branches/BRANCH'
export BUNDLE_VAR_database_resource='projects/PROJECT/branches/BRANCH/databases/DATABASE_ID'
```

Create the app first in Apps UI **without starting it**, named exactly as app_name; note its service principal client ID from Environment/Authorization. This resolves the app-identity bootstrap: the database role cannot be created for an app identity that does not yet exist. Set:

```bash
export BUNDLE_VAR_pg_user='APP_SERVICE_PRINCIPAL_CLIENT_ID'
```

Bind the existing app to the bundle before deployment (review installed CLI help if a newer version changes binding behavior):

```bash
databricks bundle deployment bind matchmaker "$BUNDLE_VAR_app_name" -t dev
```

Do not deploy a second unmanaged app with the same name. Alternatively let a first bundle deployment create the app, inspect its identity, configure role/variables, then redeploy/start after setup. Initial readiness will fail until database configuration is complete; no successful initial deployment is implied.

## 4. Grant permissions (requires database owner)

Attach the existing Autoscaling database through the DAB `resources.apps.matchmaker.resources.postgres` binding (`CAN_CONNECT_AND_CREATE`). Confirm the app service principal can connect. In the Lakebase SQL Editor, using your database owner identity:

```sql
CREATE EXTENSION IF NOT EXISTS databricks_auth;
SELECT databricks_create_role('APP_SERVICE_PRINCIPAL_CLIENT_ID', 'SERVICE_PRINCIPAL');
GRANT CONNECT ON DATABASE databricks_postgres TO "APP_SERVICE_PRINCIPAL_CLIENT_ID";
GRANT USAGE ON SCHEMA public TO "APP_SERVICE_PRINCIPAL_CLIENT_ID";
```

Role creation is a one-time action: inspect existing roles before repeating. The app binding may create/grant the role automatically; confirm rather than duplicate it. Use your owner identity for migrations. After migrations, grant app DML on these application tables, not ownership or superuser. Replace identifiers with actual quoted values:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
 consultants, skills, consultant_skills, projects, project_members, project_skills,
 collaboration_requests, request_skills, request_activity
TO "APP_SERVICE_PRINCIPAL_CLIENT_ID";
```

No sequences are needed for UUID IDs. Review app `CAN_USE` access for the test users. The app uses default identity scopes and verifies the forwarded token via workspace SCIM Me; verify that this endpoint is accessible with the Apps token in your workspace. Do not add broad `all-apis` scopes just to bypass an identity error.

## 5. Migrate and seed Lakebase explicitly

Use a terminal with the authenticated profile. The PGUSER below must be **your OAuth-enabled database role**, usually your workspace username, not the app principal: your CLI credentials mint a token for you.

```bash
source .venv/bin/activate
export DB_MODE=lakebase
export PGHOST="$BUNDLE_VAR_pg_host"
export PGDATABASE="$BUNDLE_VAR_pg_database"
export PGUSER='YOUR_OAUTH_DATABASE_ROLE'
export ENDPOINT_NAME="$BUNDLE_VAR_endpoint_name"
alembic upgrade head
alembic check
python -m backend.app.seed
python -m scripts.lakebase_probe
```

Migrations connect with the same secure engine and rotating SDK credential mechanism. Use `PGSSLMODE` neither to disable TLS nor to bypass hostname verification; the engine fixes `verify-full`. The engine uses an explicit certifi CA bundle with full hostname verification. Apply DML grants from step 4 after schema creation. Fictional seeded emails are demo data: deployed users authenticate with real workspace emails, so seed additional real test profiles only with consent, or let two real users open `/me`. Local account switching is disabled in Databricks.

Keep cloud DB_MODE variables in a dedicated terminal to avoid pointing local commands at cloud. Unset them before running the local app; tests enforce their own local `_test` database.

## 6. Validate, deploy, start

```bash
databricks bundle schema > artifacts/bundle-schema.json
.venv/bin/python scripts/check_bundle_schema.py artifacts/bundle-schema.json
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run matchmaker -t dev
databricks apps get "$BUNDLE_VAR_app_name"
```

These are repeatable commands; actual successful cloud execution is recorded in CLOUD_VERIFICATION.md. `bundle deploy` prepares the app resource and synced source; `bundle run` deploys/runs the app code. Inspect Apps deployment logs and readiness rather than assuming a returned submission means successful readiness. The minimal runtime tree generated by `python scripts/package_app.py` contains the compiled React build and excludes development ignore files; node_modules, `.env`, test outputs and secrets are excluded. Python dependencies install from root requirements.txt. FastAPI binds `0.0.0.0` on `DATABRICKS_APP_PORT` (fallback 8000); runtime command uses Python rather than shell variable interpolation.

## Optional authorized CI deployment

`.github/workflows/deploy.yml` runs only through workflow_dispatch. Configure the `databricks-dev` environment with required reviewers, workspace OAuth secrets and the listed database variables. Bootstrap/bind the app and complete database migration/grants before enabling it. Workflow creation is not evidence of a successful cloud deployment.

## 7. Live verification and persistence gate

Open the URL reported by `apps get` through the workspace UI. Authenticate as two authorized workspace users. Verify `/health`, `/ready`, `/docs`, profile save, project registration, matching self-exclusion, request exchange and authorization. Refresh `/consultants` and confirm SPA assets load, while `/api/v1/missing` returns JSON 404.

Save a unique profile summary and project name. Record their IDs; stop/start the App using Apps UI (not database deletion), reload and verify both values and request history persist. Restart again after the credential lifetime or idle scale-to-zero to verify pool renewal. These live actions cannot be replaced by local or mocked tests.

## Troubleshooting

- Missing Lakebase: inspect account quota/feature availability; contact workspace support/admin or use an eligible workspace. Record the exact account error; do not label PostgreSQL fallback as Lakebase.
- 401 identity: confirm app user authorization, forwarded token, workspace DATABRICKS_HOST and SCIM Me access; email headers are intentionally ignored.
- 503 readiness: inspect endpoint, database role name, role grants, migrated tables and trusted root certificates; never print credentials.
- Credential expiry: fresh connections trigger SDK acquisition; SDK failures propagate a safe 503. Inspect service principal access and endpoint status.
- App stops after 24h: restart within Free Edition quota.
- Deployment vars missing: supply BUNDLE_VAR values or a private `.databricks/bundle/dev/variable-overrides.json`; never commit sensitive configuration.

Live deployment and single-user smoke tests have passed. Complete two-user and long-duration acceptance checks before enterprise use.
