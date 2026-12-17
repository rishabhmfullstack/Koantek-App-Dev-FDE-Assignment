import os

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://koantek:test-only@localhost:5435/koantek_test"
)
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
if (
    url.get_backend_name() != "postgresql"
    or not url.database.endswith("_test")
    or url.host not in {"localhost", "127.0.0.1", "test-db"}
):
    raise RuntimeError("Tests require an isolated local PostgreSQL database ending in _test")
import pytest
from fastapi.testclient import TestClient
from alembic.config import Config
from alembic import command
from backend.app.main import app
from backend.app.database import engine
from backend.app.seed import seed


@pytest.fixture(scope="session", autouse=True)
def database():
    command.upgrade(Config("alembic.ini"), "head")
    seed()
    yield
    engine.dispose()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
