#!/usr/bin/env bash
set -euo pipefail
.venv/bin/ruff check backend migrations scripts
.venv/bin/alembic upgrade head
.venv/bin/alembic check
.venv/bin/pytest --cov=backend/app --cov-fail-under=80
npm run lint --prefix frontend
npm run typecheck --prefix frontend
npm run test --prefix frontend
npm run build --prefix frontend
(cd frontend && npm run e2e)
