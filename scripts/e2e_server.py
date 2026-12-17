import os
import sys
import subprocess
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://koantek:test-only@127.0.0.1:5435/koantek_test"
)
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
if url.host not in {"localhost", "127.0.0.1", "test-db"} or not url.database.endswith("_test"):
    raise RuntimeError("E2E requires a local test database")
subprocess.run([os.sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
subprocess.run([os.sys.executable, "-m", "backend.app.seed"], check=True)
import uvicorn

uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8001)
