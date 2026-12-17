# Koantek — Skill & Knowledge Matchmaker

An internal consultant directory connecting expertise across isolated engagements and time zones. Consultants maintain profiles and projects, discover peers, get explainable recommendations, and manage asynchronous collaboration with an auditable lifecycle.

Seed data contains fictional consultant profiles, engagements and requests stored in the database.

## Features and stack

Nine responsive React pages: overview, directory, consultant details, profile, engagements, skills, matchmaker, request inbox/outbox and request details. All use real REST APIs with validation, loading/error/empty states, notifications and ownership checks.

React 18, strict TypeScript, Vite, Tailwind, a shared Radix/CVA button, React Router, TanStack Query, React Hook Form, Zod and Lucide. Python 3.12, FastAPI/Pydantic V2, SQLAlchemy 2, psycopg 3, Alembic. PostgreSQL 17 locally; Lakebase Autoscaling OAuth in Databricks. Compose and GitHub Actions provide reproducible development and verification.

## Quick start — Docker

Prerequisites: Docker Engine with Compose, available ports 5434/5435/8000. On Fedora, ensure the Docker service is running and your user may access its socket. Project uses named database storage, no SELinux bind mounts.

```bash
docker compose up --build -d db app
```

This builds React, installs Python dependencies, waits for PostgreSQL, migrates and seeds once on each app start. Open **http://localhost:8000**, Swagger **http://localhost:8000/docs**, liveness **/health**, readiness **/ready**. Development account switcher defaults to Asha Rao; select Ben Carter to receive her requests. Never expose this development configuration on a public host.

## Native application development (PostgreSQL in Docker)

Use Python **3.12** and Node **22.12+**. The tested backend runtime is Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
npm ci --prefix frontend
docker compose up -d db test-db
alembic upgrade head
python -m backend.app.seed
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
npm run dev --prefix frontend
```

Open **http://localhost:5173**. Vite proxies `/api` to port 8000. No frontend secrets or environment variables are needed. Run `npm run build --prefix frontend` and restart the backend to serve the production build on port 8000, including nested SPA routes.

## Without Docker

Install PostgreSQL 17 using your Linux distribution package manager, initialize/start it using distribution instructions, then as a PostgreSQL administrator:

```sql
CREATE USER koantek WITH PASSWORD 'choose-a-local-password';
CREATE DATABASE koantek OWNER koantek;
CREATE DATABASE koantek_test OWNER koantek;
```

Set `DATABASE_URL=postgresql+psycopg://koantek:YOUR_PASSWORD@127.0.0.1:5432/koantek` in `.env`. Export `TEST_DATABASE_URL=postgresql+psycopg://koantek:YOUR_PASSWORD@127.0.0.1:5432/koantek_test`. Follow the native commands, omitting `docker compose`. Tests accept only local PostgreSQL databases whose name ends in `_test`.

## Configuration

| Variable | Local default / deployed requirement |
|---|---|
| APP_ENV | `local`, `test`, or `databricks` |
| AUTH_MODE | `dev` locally, `databricks` deployed |
| DB_MODE | `postgres` locally, `lakebase` deployed |
| DATABASE_URL | Local psycopg SQLAlchemy URL; ignored in Lakebase mode |
| CORS_ORIGINS | JSON array, local Vite origin; `[]` for same-origin deployment |
| PGHOST / PGDATABASE / PGUSER | Lakebase hostname, database and OAuth Postgres role |
| ENDPOINT_NAME | Full Lakebase Autoscaling compute resource path |
| DATABRICKS_HOST | Trusted HTTPS workspace origin; supplied by Apps runtime |
| DATABRICKS_CLIENT_ID/SECRET | Injected by Apps; never put in frontend or source |
| DATABRICKS_APP_PORT | Runtime port consumed by Python startup script |
| TEST_DATABASE_URL | Local isolated PostgreSQL test database |

`.env` and generated caches are excluded from Git, image context and bundle sync.

## Database and API

```bash
.venv/bin/alembic upgrade head
.venv/bin/alembic check
.venv/bin/python -m backend.app.seed
```

The seed command can be run again without duplicating records or overwriting existing profiles. Back up before migrations; downgrade is intended only for disposable databases. APIs are under `/api/v1`; documented at `/docs` and `/openapi.json`. PATCH profile/project endpoints accept a complete editable document, so forms share the same validation as creation; identity email cannot change. Profile creation is restricted to the authenticated email; new workspace users are also provisioned automatically on `/me`.

## Documentation

- [Testing guide](TESTING_GUIDE.md): exact test commands and manual scenarios.
- [Project handover](FINAL_REPORT.md): implementation summary and handover.
- [Test report](TEST_REPORT.md): results, coverage and remaining checks.
- [Architecture](ARCHITECTURE.md): ER diagram, scoring and security decisions.
- [Databricks deployment](DATABRICKS_DEPLOYMENT.md): workspace setup and deployment commands.
- [Compliance matrix](COMPLIANCE_MATRIX.md): requirement-to-code traceability.
- [Demo guide](DEMO_GUIDE.md) and [interview preparation](INTERVIEW_PREPARATION.md).

## Troubleshooting and limitations

Connection refused: check `docker compose ps`, `docker compose logs db`, port 5434 and DATABASE_URL. Readiness requires both connection and migrated consultant table. An empty directory means migrations/seed were omitted. Invalid time zone: use an IANA name such as `Asia/Kolkata`. Profile email is immutable by design. Only the requested consultant can accept, decline or complete; either participant may cancel Pending/Accepted requests. Terminal statuses cannot reopen.

Frontend 404: build React and restart FastAPI so assets are mounted. A nested API 404 must remain JSON rather than SPA HTML. Clear `dev-user` in browser local storage to reset a stale demo account. Test migrations never target local development or cloud databases.

Live Lakebase provisioning, permissions, workspace identity and deployment are verified in CLOUD_VERIFICATION.md. Two real-user lifecycle and one-hour token/idle recovery checks remain. Free Edition is suitable for an assignment demonstration, not commercial production. Recommendations scan the consultant set; introduce database candidate narrowing for larger directories. No email/calendar delivery, notifications service, admin roles, project membership editor or optional Lakehouse pipeline is included. Requests are asynchronous tracked records, not booked meetings. See the deployment and test reports for details.

## Deployment status and repository contents

The application has been deployed and verified on Databricks; the account-specific URL is kept out of the public repository. Retrieve your URL with `databricks apps get YOUR_APP_NAME --profile YOUR_PROFILE`, or open Apps in your workspace. See [CLOUD_VERIFICATION.md](CLOUD_VERIFICATION.md) for the verification summary.

Before deployment, run `npm run build --prefix frontend` and `python scripts/package_app.py`. Copy `deployment-variables.example.json` into `.databricks/bundle/dev/variable-overrides.json` and fill in your own workspace and database values. These private overrides are ignored; `databricks.yml` has no personal workspace default.

Publish source, tests, migrations, lockfiles, example configuration, workflows and documentation. Local `.env`, `.databricks`, `.aws`, local tooling configuration, dependencies, compiled builds, raw verification artifacts, the original assessment PDF and archived one-off scripts are excluded by `.gitignore`. Keep the original PDF and private verification evidence locally. The documented `local-only` and `test-only` PostgreSQL passwords are demonstration defaults for loopback development containers, not cloud credentials.
# Koantek-App-Dev-FDE-Assignment
