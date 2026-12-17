# Test report

Execution date: 2026-12-17. Host Fedora Workstation, Python **3.12.16** installed for this project, Node **22.23.4**, PostgreSQL **17** Docker containers, Chromium **160.0.8195.19**, Databricks CLI **1.31.0**. No SQLite was used.

## Final local results

| Category | Total | Passed | Failed | Skipped | Actual execution |
|---|---:|---:|---:|---:|---|
| Matching/validation/transition policy unit tests | 87 | 87 | 0 | 0 | Pytest executed |
| Mocked Databricks identity/credential boundary tests | 4 | 4 | 0 | 0 | Pytest executed; not live cloud |
| PostgreSQL API/integrity/integration tests | 12 | 12 | 0 | 0 | Real isolated koantek_test database |
| Backend combined | 103 | 103 | 0 | 0 | 97.10% statement coverage, 80% threshold passed |
| Frontend components/forms/API/filter tests | 12 | 12 | 0 | 0 | Vitest 5.1.2, React Testing Library |
| Browser E2E scenarios | 7 | 7 | 0 | 0 | Actual production FastAPI + Chromium + PostgreSQL |
| Ruff | — | — | 0 | — | Passed backend/migrations/scripts |
| ESLint | — | — | 0 | — | Passed |
| TypeScript strict check | — | — | 0 | — | Passed |
| Vite production build | — | — | 0 | — | Passed Vite 8.4.4 |
| Migration apply and model drift | 2 revisions | — | 0 | — | Applied and Alembic check passed |
| Idempotent seed | — | — | 0 | — | Repeated locally; also automated assertion |
| Docker full image | 1 | 1 | 0 | 0 | Multi-stage build succeeded |
| Docker smoke and restart persistence | 1 workflow | 1 | 0 | 0 | Health/readiness/Swagger/nested route/API passed; saved marker survived restart and original restored |
| Offline DAB schema check | 1 | 1 | 0 | 0 | YAML against actual CLI-generated JSON schema |
| Authenticated DAB validate | 1 final check | 1 | 0 | 0 | Strict validation passed against the real workspace |
| Live Lakebase / Apps HTTP smoke | 8 checks | 8 | 0 | 0 | Health/readiness/Swagger/SPA/identity/dashboard/recommendations/API 404 |
| Live single-user workflows | 1 workflow | 1 | 0 | 0 | Profile, project, matching, request creation, authorization and cancellation |
| Live Chromium UI | 1 workflow | 1 | 0 | 0 | Dashboard, directory, nested refresh and screenshots |
| Live redeployment persistence | 1 workflow | 1 | 0 | 0 | Profile, engagement and request history survived process replacement; summary restored |
| GitHub Actions hosted run | — | — | — | — | Workflow configured; hosted execution not performed |

Backend test breakdown is based on collection reports, with the 75 parameterized actor/state cases included in unit count. Backend coverage includes routes, models, schemas, auth, repository, scoring, database configuration and seed. The seed branch coverage depends on whether the isolated database has previous fictional data. Business rule and authorization functions are covered by meaningful actor/state assertions. Python static typing is not separately configured.

## Browser scenarios

1. Profile summary/skills save, reload and persisted values.
2. Real project with technology associations, save/reload/list.
3. Backend skill/proficiency/availability search and consultant detail.
4. Ordered matches, explanations and self-exclusion.
5. Asha→Ben request, Outgoing/Incoming, acceptance/completion and Asha sees terminal state.
6. Invalid profile, unauthorized profile edit and self-request errors; full negative lifecycle API matrix supplements browser coverage.
7. Production assets, API functionality, API missing route JSON 404 and nested SPA refresh.

API tests additionally exercise skill uniqueness, duplicate associations, unknown foreign keys, self-request database constraint, request privacy, cancellation before/after acceptance, decline, immutable email, pagination, input bounds, safe database 503 and idempotent seed. Cloud unit tests exercise the actual registered SQLAlchemy credential listener with SDK mocks and verify that email headers cannot replace token-derived identity.

## Defects found and resolved

- The development host defaulted to Python 3.15; the application and tests were run with the supported Python 3.12 runtime.
- Initial E2E process could not import backend: explicitly added repository root to Python import path.
- Zod patched version changed numeric input inference: use React Hook Form valueAsNumber with numeric schema.
- Browser dropdown/text selectors were ambiguous: use explicit combobox/link role names.
- Account-switch test raced the reload: wait for new account's Overview before next navigation.
- Case-insensitive skill precheck alone could race: added database unique lower(name) index and direct constraint test.
- Initial dependency manifests had known advisories: upgraded FastAPI/Starlette/Pydantic/Pytest and Vite/Router/Zod/Vitest/Playwright ecosystem. Final npm audit and pip-audit report zero known vulnerabilities at execution time.
- Docker runtime omitted httpx because it was initially classified as test-only: moved it into production requirements and rebuilt/retested the container.
- International date-line offsets can differ by 26 hours: normalized the difference modulo 24 before circular-distance scoring and added a regression test.
- An already-running server started before the React build did not mount assets: production verification starts after build; Docker copies build before startup. README explicitly requires restart after native build.

## Artifacts (local-only; excluded from the public repository)

- `artifacts/backend-tests.txt`, `backend-junit.xml`, `backend-coverage.json`.
- `artifacts/frontend-tests.txt`, `frontend-build.txt`, `frontend-lint.txt`, `frontend-typecheck.txt`, `frontend-dependencies.txt`.
- `artifacts/playwright.txt`, `playwright-junit.xml`, `dashboard.png`, `directory.png`.
- `frontend/playwright-report/` (HTML), `frontend/test-results/` (failure traces/screenshots when retained on a failed run; a successful rerun may clear them).
- `artifacts/bundle-schema.json`, `bundle-schema-check.txt`, `bundle-validation.txt`.
- `artifacts/docker-build.txt`, `docker-start.txt`, `docker-smoke.txt` (actual successful container smoke and restart persistence results).
- `artifacts/npm-audit.json`, `python-audit.json` (final reports). Initial audit output is historical and not the final result.

## Remaining checks

Live workspace authentication and provisioning are now verified. Lakebase migrations/seed/TLS, app permissions, strict bundle validation, deployment, forwarded-token identity, actual cloud HTTP workflows and Chromium UI passed. See CLOUD_VERIFICATION.md. Two distinct real workspace users have not completed an acceptance lifecycle together; one-hour token expiry/idle recovery and hosted GitHub Actions remain untested. Optional analytics is deferred. No known failing core local tests remain.
