# Architecture

The application runs as a modular monolith. React handles the user interface, FastAPI exposes the API, and SQLAlchemy manages data in PostgreSQL. The deployed version runs on Databricks Apps with Lakebase Autoscaling.

## Application layout

```mermaid
flowchart LR
  U[Consultant browser] --> R[React + TypeScript]
  R -->|same origin /api/v1| F[FastAPI modular monolith]
  F --> A[Verified identity and ownership]
  F --> S[Matching and request services]
  S --> Q[Repository / SQLAlchemy unit of work]
  A --> Q
  Q --> P[(Local PostgreSQL 17)]
  Q --> L[(Lakebase Autoscaling)]
  SDK[Databricks SDK application identity] -->|fresh OAuth credential on connect| L
  D[DAB app resource] --> AP[Databricks Apps proxy and runtime]
  AP --> F
```

During development, Vite and FastAPI run on separate ports. Vite proxies API requests to the backend. For deployment, the frontend is compiled and included in the runtime package. FastAPI serves the files and handles nested browser routes; `/api` and `/assets` are excluded from the SPA fallback.

The backend uses synchronous database calls. FastAPI runs these handlers in its thread pool, so they do not block the event loop. This keeps the database, migration and testing setup straightforward without introducing a task queue or extra services.

## Frontend

`frontend/src/App.tsx` contains the routes and page components. The pages cover the dashboard, directory, consultant details, profile, engagements, skills, matching, requests and request details.

TanStack Query fetches and caches server data. Mutations invalidate the relevant queries after a save. React Hook Form and Zod handle form state and client validation; Pydantic validates the request again on the server. Shared TypeScript types describe API responses. Tailwind and the Radix/CVA button component provide consistent styling and interaction states.

## Backend

| Module | Responsibility |
|---|---|
| `config.py` | Environment settings and deployment checks |
| `database.py` | Engine, connection pool and request-scoped sessions |
| `models.py` | Tables and relationships |
| `schemas.py` | Request validation and response models |
| `auth.py` | Identity verification and ownership checks |
| `repository.py` | Resource lookup and skill resolution |
| `services.py` | Match scoring and request transition rules |
| `main.py` | HTTP routes, error handling, logging and frontend serving |
| `seed.py` | Idempotent fictional demonstration data |

Each API request gets a database session. Successful requests commit; exceptions roll back the transaction. The dependency closes the session afterward.

## Data model

```mermaid
erDiagram
  consultants ||--o{ consultant_skills : knows
  skills ||--o{ consultant_skills : categorized
  consultants ||--o{ project_members : participates
  projects ||--o{ project_members : includes
  projects ||--o{ project_skills : uses
  skills ||--o{ project_skills : technology
  consultants ||--o{ projects : owns
  consultants ||--o{ collaboration_requests : sends
  consultants ||--o{ collaboration_requests : receives
  collaboration_requests ||--o{ request_skills : concerns
  skills ||--o{ request_skills : topic
  collaboration_requests ||--o{ request_activity : records
  consultants ||--o{ request_activity : acts
  consultants {
    uuid id PK
    string email UK
    string full_name
    string timezone
    boolean available
  }
  skills {
    uuid id PK
    string name UK
  }
  consultant_skills {
    uuid consultant_id PK,FK
    uuid skill_id PK,FK
    string proficiency
  }
  projects {
    uuid id PK
    uuid owner_id FK
    string domain
    string status
  }
  project_members {
    uuid project_id PK,FK
    uuid consultant_id PK,FK
  }
  project_skills {
    uuid project_id PK,FK
    uuid skill_id PK,FK
  }
  collaboration_requests {
    uuid id PK
    uuid sender_id FK
    uuid recipient_id FK
    string status
    datetime preferred_date
  }
  request_skills {
    uuid request_id PK,FK
    uuid skill_id PK,FK
  }
  request_activity {
    uuid id PK
    uuid request_id FK
    uuid actor_id FK
    string status
    datetime created_at
  }
```

A consultant can have several skills and engagements. `consultant_skills` stores proficiency because the level belongs to a consultant's knowledge of a skill, rather than to the skill itself. Projects have members and technologies through separate association tables. Creating a project registers its owner as a member; editing other memberships is outside the current scope.

Each collaboration request has a sender, recipient, related skills and status history. UUID primary keys identify records. Foreign keys and composite primary keys prevent broken references and duplicate associations. Database checks restrict proficiency, experience, request type, priority and status, and reject self-requests. A unique index on `lower(skills.name)` prevents case-variant duplicates even when two requests arrive together.

Timestamps use UTC-aware values. Preferred dates must include a timezone. Names, foreign keys, availability, timezone and status fields have indexes for common lookups. Leading-wildcard substring search still requires scanning matches; a larger directory may need a search index after extension support and query plans are reviewed.

## API conventions

Resource APIs use `/api/v1`. Collection endpoints support backend filtering, stable ordering and bounded pagination. Skill and proficiency filters apply to the same skill association. OpenAPI documentation is available at `/docs`.

Profile and project PATCH requests send the complete editable form. Skills PUT replaces the consultant's skill list in one transaction. This gives the forms a single validation contract and avoids partially saved skill sets.

Errors use `{"error":{"message":"..."}}`. Validation errors also include field names and messages. Typical status codes are 401 for invalid identity, 403 for forbidden actions, 404 for missing resources, 409 for duplicate data or invalid transitions, 422 for invalid input and 503 for database failures. Logs contain method, path, status and duration; they omit tokens, request bodies and SQL parameters.

## Identity and permissions

Local development uses `X-Dev-User` with seeded accounts. The dropdown reloads the application with the selected account. Configuration checks prevent this mode from running inside Databricks Apps.

In Databricks, the backend reads `X-Forwarded-Access-Token` and verifies it through the configured workspace's SCIM Me endpoint. The returned identity determines the consultant profile. Forwarded email headers and local account headers cannot override it. The workspace URL is a private deployment variable, and the app must run behind the Databricks proxy. The deployed token-verification path has been tested with a real workspace account.

New workspace users receive a profile on first access. Email is fixed by their identity. Consultants can edit their own profiles and projects. Only request participants can read a request, and only the recipient can accept, decline or complete it. Either participant can cancel while it is Pending or Accepted.

The app service principal supplies database access. Application checks enforce each user's ownership rules on top of those shared database permissions. Tokens stay on the server. Deployed requests are same-origin, and development CORS allows only the configured frontend origin.

## Request lifecycle

Allowed transitions are Pending → Accepted → Completed, Pending → Declined, and Pending or Accepted → Cancelled. Terminal states cannot reopen.

A transition locks the request row, checks its current state and actor, and writes the new status and history entry in one transaction. This prevents concurrent updates from overwriting each other or leaving history out of sync.

## Match scoring

Matching uses five fixed weights:

| Factor | Maximum points | Calculation |
|---|---:|---|
| Skill coverage | 50 | Matching required skills divided by all required skills |
| Proficiency | 20 | Sum of matched proficiency fractions divided by required skill count |
| Availability | 15 | Full points when available |
| Timezone | 10 | Similarity of circular UTC offsets at the scoring instant |
| Domain | 5 | Exact, case-insensitive match with an active project domain |

Proficiency values are Beginner=1, Intermediate=2, Advanced=3 and Expert=4. Each matched level contributes `level / 4`. Missing requested skills therefore reduce both coverage and proficiency points.

Timezone distance is calculated modulo 24 before taking the shorter distance around the clock. The score is `10 × max(0, 1 − distance/12)`. Offsets are evaluated at the same instant to account for daylight saving changes. This is a collaboration heuristic, not a meeting scheduler.

A nonempty skill selection takes precedence over the current profile's skills. When there are no required skills, coverage and proficiency contribute zero; other factors can still contribute up to 30 points. Missing domain or timezone information contributes zero for that factor.

The current consultant is excluded. Results round to two decimal places and sort by score descending, then UUID for ties. Each result includes the matching skills, profile proficiency, availability and a short score explanation.

## Lakebase connections and deployment

The deployed engine uses psycopg with `verify-full` and the certifi CA bundle. A SQLAlchemy `do_connect` listener requests a fresh password from `postgres.generate_database_credential()` whenever a physical connection opens. Pool pre-ping handles stale connections, and the 45-minute recycle limit replaces connections before credentials reach their usual one-hour lifetime.

The pool allows five retained connections and five overflow connections per worker. A multi-worker deployment must budget the combined connection count. Already-open sessions reuse their authenticated connection; they do not request a token for every query.

The bundle binds an existing Lakebase Autoscaling database to the app. Migrations and seeding run separately with an authorized database role. `scripts/package_app.py` packages the backend, runtime configuration, migrations and compiled frontend without development ignore files. The startup script binds FastAPI to the Databricks runtime port.

Live database connectivity, deployment, single-user workflows and data persistence after app redeployment have passed. Two-real-user acceptance/completion and a full-hour expiry/idle recovery exercise remain to be tested. See [CLOUD_VERIFICATION.md](CLOUD_VERIFICATION.md).

## Current limits

Matching scans the consultant directory and should narrow candidates in SQL before scaling to a much larger dataset. There is no email delivery, calendar integration, member editor or analytics pipeline. A production rollout also needs organization-level visibility, rate limits, audit retention, monitoring and backup/restore procedures.
