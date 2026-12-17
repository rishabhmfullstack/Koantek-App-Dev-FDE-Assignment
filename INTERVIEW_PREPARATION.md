# Technical discussion notes

These notes cover the main implementation choices and the questions likely to come up during a code walkthrough.

## Frontend

**Why React and TypeScript?** The application has several related forms, filters and request views. React makes those interactions straightforward, while strict TypeScript catches mismatched API fields and nullable values during development. Runtime validation still happens on the server.

**How is state managed?** TanStack Query handles API data and cache invalidation. React Hook Form manages form inputs, and Zod checks the values before submission. Local component state is used for filters and dialogs.

**What happens during a save?** The form sends a validated document, the backend applies ownership and business rules, and the client invalidates cached data after success. Errors stay visible through field messages or notifications.

## Backend and data model

**Why FastAPI?** It provides Pydantic validation, dependency injection and OpenAPI documentation with relatively little infrastructure. Database sessions and identity checks are shared dependencies.

**Why a monolith?** These workflows use the same data and transaction rules. A single service is easier to deploy and test than separate services for profiles, matching and requests.

**Why association tables?** Consultants can have many skills, and skills can belong to many consultants. Proficiency belongs on that relationship. Projects and request topics use similar join tables so foreign keys and uniqueness rules remain enforceable.

**How are transactions handled?** Each request gets a session. Success commits, failure rolls back, and the session closes afterward. A status update also locks the collaboration row so concurrent changes cannot overwrite its state or history.

**Why synchronous SQLAlchemy?** The current database workload is small, and the synchronous stack keeps migration and testing code simple. FastAPI runs synchronous handlers in a thread pool. Moving to async would be a performance decision based on measurements.

**Which indexes matter?** Foreign-key lookups, names, availability, timezone and status are indexed. `lower(skills.name)` is unique. A B-tree is less useful for leading-wildcard substring searches, so larger directories may need a dedicated search index.

## Matching and requests

**How is a match scored?** Skill coverage contributes 50 points, proficiency 20, availability 15, timezone 10 and active project domain 5. Missing requested skills reduce both coverage and proficiency. The current consultant is excluded, and a UUID tie break keeps equal-score ordering stable.

**Why deterministic scoring?** It is easy to inspect, test and explain. The result tells the user which skills matched and how the collaboration factors contributed. It does not infer knowledge from free-form text.

**How are timezones compared?** The algorithm compares UTC offsets at the same instant, normalizes the difference modulo 24, and uses the shorter distance. This handles daylight saving changes and the international date line. It is an availability hint, not calendar scheduling.

**Who can change a request?** The recipient can accept, decline or complete it. Either participant can cancel a Pending or Accepted request. Only participants can read it, and terminal states cannot reopen.

## Databricks and security

**Why Lakebase?** It provides the PostgreSQL transaction model required by the app within the target Databricks platform. Lakehouse/Delta is better suited to analytical workloads; it is not the transactional store for these forms and requests.

**How is identity verified?** Local development uses a seeded-account selector. In Databricks Apps, the backend verifies the forwarded access token against the configured workspace and takes the email from that response. Client email headers cannot choose an identity.

**How are database credentials renewed?** A connection listener asks the SDK for a fresh Lakebase credential whenever a physical connection opens. Pre-ping checks reused connections, and a 45-minute recycle limit replaces them before the usual one-hour token lifetime. A full-duration idle/expiry exercise is still pending.

**What does the bundle manage?** The app resource, runtime settings, source package and Lakebase database binding. Database migrations and grants run separately with an authorized role. The package includes the React build, and FastAPI serves it on the runtime port.

**What has been tested?** Business rules, the actor/state matrix, real PostgreSQL API and constraint behavior, frontend forms and states, and seven local browser workflows. Live checks also covered identity, APIs, browser rendering and persistence after redeployment. Two distinct real workspace users have not yet completed the full lifecycle together.

## Next steps

For larger usage, narrow matching candidates in SQL, inspect query plans and pool limits, and consider bounded identity caching. Before an enterprise rollout, add organization-level visibility, rate limits, audit retention, monitoring and tested backup/restore procedures. Hosted CI, the two-user cloud workflow and long-duration recovery remain on the validation list.
