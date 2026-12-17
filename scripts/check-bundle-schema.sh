#!/usr/bin/env bash
set -euo pipefail
mkdir -p artifacts
databricks bundle schema > artifacts/bundle-schema.json
.venv/bin/python scripts/check_bundle_schema.py artifacts/bundle-schema.json
