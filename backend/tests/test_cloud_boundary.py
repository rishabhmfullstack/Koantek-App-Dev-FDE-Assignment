import uuid
from unittest.mock import MagicMock, patch
import httpx
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from backend.app.auth import verified_email, current_user
from backend.app.config import settings
from backend.app.database import make_engine
from backend.app.schemas import RequestInput
from pydantic import ValidationError


def request(headers=None):
    return Request(
        {"type": "http", "headers": [(k.encode(), v.encode()) for k, v in (headers or {}).items()]}
    )


def test_verified_workspace_token(monkeypatch):
    monkeypatch.setattr(settings, "auth_mode", "databricks")
    monkeypatch.setenv("DATABRICKS_HOST", "https://fixed-workspace.example.com")
    with patch("backend.app.auth.httpx.Client") as factory:
        client = factory.return_value.__enter__.return_value
        client.get.return_value.json.return_value = {"userName": "VERIFIED@example.com"}
        assert (
            verified_email(
                request({"x-forwarded-access-token": "user-token", "x-forwarded-email": "spoof@example.com"})
            )
            == "verified@example.com"
        )
        assert (
            client.get.call_args.args[0] == "https://fixed-workspace.example.com/api/2.0/preview/scim/v2/Me"
        )
        client.get.side_effect = httpx.ConnectError("unavailable")
        with pytest.raises(HTTPException) as error:
            verified_email(request({"x-forwarded-access-token": "user-token"}))
        assert error.value.status_code == 401
    with pytest.raises(HTTPException):
        verified_email(request({"x-forwarded-email": "spoof@example.com"}))


def test_first_login_provisions_profile(monkeypatch):
    monkeypatch.setattr(settings, "auth_mode", "databricks")
    db = MagicMock()
    db.scalar.return_value = None
    user = current_user(request(), db, "new@example.com")
    assert user.email == "new@example.com"
    db.add.assert_called_once()


def test_lakebase_rotates_on_physical_connections(monkeypatch):
    for key, value in {
        "db_mode": "lakebase",
        "pghost": "endpoint.example.com",
        "pguser": "sp-id",
        "endpoint_name": "projects/p/branches/b/endpoints/e",
    }.items():
        monkeypatch.setattr(settings, key, value)
    with patch("databricks.sdk.WorkspaceClient") as factory:
        client = factory.return_value
        client.postgres.generate_database_credential.return_value.token = "fresh-token"
        engine = make_engine()
        # Test the actual registered SQLAlchemy connect listener, without contacting a cloud endpoint.
        params = {}
        for listener in engine.dialect.dispatch.do_connect:
            listener(None, None, [], params)
        assert params["password"] == "fresh-token"
        client.postgres.generate_database_credential.assert_called_with(endpoint=settings.endpoint_name)
        assert engine.url.host == "endpoint.example.com"
        engine.dispose()


def test_naive_deadline_rejected():
    with pytest.raises(ValidationError):
        RequestInput(
            recipient_id=uuid.uuid4(),
            title="Valid title",
            description="A valid description",
            request_type="Knowledge Sharing",
            preferred_date="2026-12-20T12:00:00",
        )
