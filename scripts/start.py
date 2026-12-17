import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn

uvicorn.run("backend.app.main:app", host="0.0.0.0", port=int(os.getenv("DATABRICKS_APP_PORT", "8000")))
