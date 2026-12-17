"""Validate source YAML against the installed CLI's actual generated JSON schema.

Go schema uses Unicode regexp classes. Our config identifiers are ASCII, so map
those classes to ASCII equivalents for Python's JSON Schema validator.
This is a structural check; authenticated bundle validation remains separate.
"""

import json
import re
import sys
from pathlib import Path
import yaml
from jsonschema import Draft202012Validator

schema = json.loads(Path(sys.argv[1]).read_text())


def compatible(value):
    if isinstance(value, dict):
        return {k: compatible(v) for k, v in value.items()}
    if isinstance(value, list):
        return [compatible(v) for v in value]
    if isinstance(value, str):
        return value.replace(r"\p{L}", "A-Za-z").replace(r"\p{N}", "0-9")
    return value


schema = compatible(schema)
config = yaml.safe_load(Path("databricks.yml").read_text())
errors = list(Draft202012Validator(schema).iter_errors(config))
if errors:
    for error in errors:
        print(".".join(map(str, error.path)), error.message)
    sys.exit(1)
print("Bundle YAML conforms to the installed CLI JSON schema (offline structural check).")
app = yaml.safe_load(Path("app.yaml").read_text())
assert set(app) <= {"command", "env", "health_check"}
assert app["health_check"]["path"] == "/ready"
assert re.fullmatch(r"/[a-z/]*", app["health_check"]["path"])
print("app.yaml uses documented execution and readiness fields.")
