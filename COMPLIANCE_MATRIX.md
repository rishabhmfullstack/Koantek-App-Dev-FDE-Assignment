# Requirements checklist

This checklist links each feature to its implementation and tests. Local results are in [TEST_REPORT.md](TEST_REPORT.md); deployed results are in [CLOUD_VERIFICATION.md](CLOUD_VERIFICATION.md).

| Requirement | Implementation | Verification and limits |
|---|---|---|
| React and strict TypeScript | `frontend/src/`, `frontend/tsconfig.json` | Type check and production build passed |
| FastAPI and versioned REST APIs | `backend/app/main.py`, `schemas.py` | PostgreSQL API tests and OpenAPI documentation |
| Dashboard | Dashboard route and `/dashboard/summary` | Database metrics, recommendations and personal request activity |
| Profile editing | Profile routes, `ProfileForm`, `Expertise` | Save/reload, validation, immutable email and owner checks |
| Engagements | Project routes, `ProjectForm`, project tables | Create/edit and technology persistence; membership editor not included |
| Skills and proficiency | Skill routes, consultant-skill associations | Association uniqueness, proficiency validation and case-insensitive catalog index |
| Consultant discovery | Directory API and page | Backend name/skill/domain/proficiency/availability/timezone filters and pagination |
| Explainable matching | `services.score_match`, matching routes | Weight calculations, missing inputs, timezone edge cases, ordering and self-exclusion |
| Collaboration requests | Request routes and pages | Types, topics, priority, deadline and incoming/outgoing lists |
| Request lifecycle | `authorize_transition`, locked status update | 75 actor/state combinations, request privacy, history and browser lifecycle |
| Relational database | `models.py`, Alembic revisions | Nine tables, UUIDs, foreign keys, indexes, UTC timestamps and constraints |
| Seed data | `seed.py` | Idempotent fictional consultants, skills, projects and requests |
| Local authentication | `auth.py`, `config.py`, account dropdown | Seeded account switching and deployed-mode restrictions |
| Databricks identity | `verified_email`, trusted workspace variable | Live token-derived identity; spoofed identity tests |
| Ownership and safe errors | API guards, session dependency and error handlers | Forbidden mutations, invalid inputs, conflicts and safe database 503 |
| Lakebase | `database.py`, cloud database scripts | Live OAuth/TLS connection, migrations, seed and role grants |
| Credential renewal | Connection listener, pre-ping and pool recycle | Listener tests and live fresh connections; full-hour recovery test pending |
| Databricks Apps | `app.yaml`, startup and packaging scripts | Deployed readiness, browser assets, nested refresh and API routing |
| Bundle deployment | `databricks.yml` | Offline schema check, strict authenticated validation and live deployment |
| Local setup | Dockerfile, Compose and environment examples | Image build, startup and restart persistence; native PostgreSQL setup also documented |
| Backend tests | `backend/tests/` | 103 passed, 97.10% coverage; real isolated PostgreSQL |
| Frontend tests | `frontend/src/App.test.tsx` | 12 passed |
| Browser tests | `frontend/e2e/` | Seven local Chromium scenarios passed |
| Cloud workflows | Deployment verification scripts and reports | Live single-user workflows and browser checks passed; two-real-user lifecycle pending |
| Persistence | Local restart and cloud redeployment checks | Profile, engagement and request history retained |
| Code quality | Ruff, ESLint, TypeScript and build scripts | Checks passed; no separate Python static type checker configured |
| CI and deployment workflow | `.github/workflows/` | Configured; hosted execution not yet run; deployment requires manual dispatch |
| Documentation | Setup, architecture, deployment, test and demo guides | Commands, diagrams, results and remaining checks documented |
| Optional analytics | Future enhancement | Not implemented |

Before a wider rollout, complete the two-real-user workflow and long-duration connection checks, run CI in the hosted repository, and review access policy, rate limits, retention and backup procedures.
