# Testing and manual acceptance

## Prerequisites and safe database boundary

Use Python 3.12, Node 22.12+, installed project dependencies and two local PostgreSQL databases. Compose maps development to 5434 and disposable tests to 5435. Automated tests reject remote hosts, non-PostgreSQL engines and database names not ending in `_test`. They migrate and seed, then create/update only test records. They do not drop or truncate existing user databases. Repeated runs may add additional fictional projects/requests/skills in the test database; the development database is independent.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
npm ci --prefix frontend
docker compose up -d db test-db
```

Install Python 3.12 and the Databricks CLI using your normal development environment; the repository does not depend on machine-specific installations.

## Independent quality commands

From repository root:

```bash
.venv/bin/ruff check backend migrations scripts
.venv/bin/pytest backend/tests/test_services.py -q
.venv/bin/pytest backend/tests/test_cloud_boundary.py -q
.venv/bin/pytest backend/tests/test_api.py -q
.venv/bin/pytest --cov=backend/app --cov-fail-under=80 --cov-report=term-missing --junitxml=artifacts/backend-junit.xml
npm run lint --prefix frontend
npm run typecheck --prefix frontend
npm run test --prefix frontend
npm run build --prefix frontend
```

These unit invocations also run the guarded PostgreSQL migration/seed session fixture. Test database override, if needed:

```bash
export TEST_DATABASE_URL='postgresql+psycopg://koantek:test-only@127.0.0.1:5435/koantek_test'
```

Frontend unit tests stub fetch deliberately to test loading/error/API behavior in isolation; Playwright always uses actual backend and PostgreSQL. Pytest's cloud boundary tests mock Databricks SDK/Me responses and do **not** prove a live deployment.

## Playwright and production build

```bash
npm run build --prefix frontend
cd frontend
npx playwright install chromium
npm run e2e
npx playwright show-report
```

Playwright starts a production-style FastAPI process on **8001**, applies migrations and seeds only the test database, and stops the server when finished. Keep 8001 free. On supported Linux CI use `npx playwright install --with-deps chromium`. Fedora uses Playwright's Ubuntu fallback browser; actual session execution determines compatibility, not an assumption.

Raw screenshots, logs and traces are generated locally or by the configured CI workflow and are excluded from source control because they may contain account metadata. Screenshots: `artifacts/dashboard.png`, `artifacts/directory.png`. JUnit: `artifacts/playwright-junit.xml`. Failure traces/screenshots: `frontend/test-results/`; HTML report: `frontend/playwright-report/`. Test output: `artifacts/playwright.txt`. Trace viewer: `cd frontend && npx playwright show-trace test-results/PATH/trace.zip`.

## Migration and seed checks

```bash
.venv/bin/alembic upgrade head
.venv/bin/alembic check
.venv/bin/python -m backend.app.seed
.venv/bin/python -m backend.app.seed
```

Expected: no schema drift; second seed run preserves records without duplicate profiles, catalog entries, projects or the initial request. Never downgrade a database that contains valuable data. Database constraint tests and uniqueness checks execute against real PostgreSQL.

## Browser walkthrough (development identity)

Start the application following README. Open http://localhost:8000 (production build) or http://localhost:5173 (Vite). All scenarios assume the backend and migrated/seeded development database are available.

Sample accounts:

| Account | Email | Role in demo |
|---|---|---|
| Asha Rao | asha@demo.koantek.com | Sender; Python/SQL/Databricks, Asia/Kolkata |
| Ben Carter | ben@demo.koantek.com | Recipient; Python/FastAPI/AWS, Europe/London |
| Maya Chen | maya@demo.koantek.com | Unrelated third user for authorization |

Use the **Demo account** dropdown. This reloads the application with a new identity; wait for Overview before navigating. There are no passwords in local mode. Cloud mode uses real workspace identities and has no dropdown.

### 1. Dashboard

Objective: verify real database metrics. As Asha open Overview; expect six seeded consultants initially, fifteen skills, six active engagements and personal request activity. Create a new skill/project in later steps, return and verify counts change. Loading states appear during fetch; stopping PostgreSQL and refreshing produces a safe error with Retry, restoring it allows recovery. Do not stop shared/deployed databases for this manual check.

### 2. Profile and persistence

Objective: edit your own professional context. Open My profile, set summary to `I help with reliable ingestion patterns.`, job title `Senior Data Engineer`, years `9`, time zone `Asia/Kolkata`, availability checked. Save profile; expect success toast. Select FastAPI in expertise, choose Advanced, Save expertise. Refresh; expect all values and skills to remain. Email is read-only because it identifies the logged-in user. Years `-1` or name `A` must fail validation without saving.

### 3. Engagement registration and edit

Objective: record non-confidential project context. Open Engagements → Register project. Enter `Finance knowledge exchange`, domain `Finance`, description `Fictional data platform modernization`, timezone `Asia/Kolkata`, assistance `Review Delta Lake schema evolution`. Select Databricks/Delta Lake/SQL and save. Expect project card and selected technology badges; refresh persists it. Use Edit project to set On Hold and save; only your project shows edit controls. No client-sensitive data should be entered.

### 4. Skill catalog

Objective: add and associate expertise. Open Skills & expertise, add `Terraform`, expect success and a new checkbox. Add `terraform` again; expect a duplicate error. Select Terraform, proficiency Intermediate, Save expertise. Expect it on your directory profile after refresh. Uncheck and save to remove the association while retaining the shared catalog entry.

### 5. Directory

Objective: backend search/filter correctness. Open directory; search skill `Python`, proficiency Expert, availability Available. Expect Asha and Ben, excluding busy Diego. Add domain `Finance` or exact timezone `Europe/London` to narrow. Clear filters and search name `Maya`. Open her card and expect profile skills/project context. Pagination is visible and bounded; after more than six consultants exist, Next changes records. Empty search `no-such-consultant` displays an empty state.

### 6. Explainable matching

Objective: recommendations exclude self and have meaningful scores. As Asha select Python and FastAPI in Matchmaker, optional domain Finance and timezone Asia/Kolkata, then Find matches. Expect score descending, overlapping skills and proficiency details, availability and readable weighted explanation. Asha is excluded. Empty skill selection uses her profile skills. Invalid timezone `Fake/Zone` returns a validation error without crashing.

### 7. Knowledge-sharing lifecycle

Objective: collaborate across two accounts. As Asha open Ben from Directory; request title `Review retry architecture`, description `Please share patterns for safe ingestion retries.`, type Knowledge Sharing, priority Normal, optional date and Python/FastAPI topics. Send; expect Pending detail with initial history. Open Collaboration → Outgoing; request appears. Switch to Ben and wait for Overview; open Incoming and this request. Accept, confirm; expect Accepted and new audit event. Complete, confirm; expect Completed and three history events. Switch to Asha, open Outgoing/detail; expect the same terminal state. No action buttons allow reopening.

### 8. Decline, cancellation and security

Objective: enforce actor/state constraints. Create a second request Asha→Ben. As Ben Decline and confirm; expect Declined. Create a third, as Asha Cancel and confirm while Pending. Create a fourth, Ben accepts, then either participant may cancel. As sender Asha, Accept/Decline/Complete controls are absent. On your own consultant detail the request form is replaced by Edit my profile. Unrelated Maya must receive 403 opening another pair's request URL. Use API tests for self-request, unauthorized profile update and invalid transitions; API docs allow manual equivalent calls with development identity headers. None should mutate data on failure.

### 9. Production routing and restart

Objective: compiled build and durable storage. Run production build and restart FastAPI, open `/consultants` directly and refresh; expect working page/assets. `/api/v1/missing` must return JSON 404. Save a unique summary/project, note IDs and stop/restart only the app (Ctrl-C/restart uvicorn or `docker compose restart app`). Reload and expect data/history unchanged. PostgreSQL named volume persists app/container restarts; `docker compose down -v` would destroy the local volume and is not part of this workflow.

### 10. Cloud smoke tests

Use the deployment guide after authenticating and granting resources. Repeat profile/project/matching/request workflows with two real workspace users. Verify readiness and nested refresh, restart App through workspace UI, and check persisted values. Verify idle/one-hour credential renewal. These are manual acceptance gates until actually executed in your target workspace.
