from datetime import datetime, timezone
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from backend.app.services import score_match, authorize_transition
from backend.app.schemas import Profile, RequestInput
from backend.app.config import Settings


def test_perfect_match():
    r = score_match(["a"], {"a": "Expert"}, True, "UTC", "UTC", True)
    assert r["score"] == 100
    assert r["components"] == {
        "skill_overlap": 50,
        "proficiency": 20,
        "availability": 15,
        "timezone": 10,
        "domain": 5,
    }


@pytest.mark.parametrize(
    "level,points", [("Beginner", 5), ("Intermediate", 10), ("Advanced", 15), ("Expert", 20)]
)
def test_proficiency(level, points):
    r = score_match(["a"], {"a": level}, False, None, None, False)
    assert r["score"] == 50 + points


def test_partial_and_missing():
    assert score_match([], {}, False, None, None, False)["score"] == 0
    assert score_match(["a", "b"], {"a": "Expert"}, False, None, None, False)["score"] == 35
    assert score_match(["a", "a"], {"a": "Expert"}, False, None, None, False)["score"] == 70


@pytest.mark.parametrize(
    "source,target,expected",
    [("UTC", "UTC", 10), ("Asia/Kolkata", "UTC", 10 * (1 - 5.5 / 12)), ("Etc/GMT+12", "Etc/GMT-12", 10)],
)
def test_timezones(source, target, expected):
    r = score_match([], {}, False, source, target, False, datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert r["components"]["timezone"] == pytest.approx(expected)


@pytest.mark.parametrize("current", ["Pending", "Accepted", "Completed", "Declined", "Cancelled"])
@pytest.mark.parametrize("target", ["Pending", "Accepted", "Completed", "Declined", "Cancelled"])
@pytest.mark.parametrize("actor", ["sender", "recipient", "stranger"])
def test_state_actor_matrix(current, target, actor):
    valid = target in {
        "Pending": {"Accepted", "Declined", "Cancelled"},
        "Accepted": {"Completed", "Cancelled"},
    }.get(current, set())
    authorized = actor in {"sender", "recipient"} and (target == "Cancelled" or actor == "recipient")
    if valid and authorized:
        authorize_transition(current, target, actor, "sender", "recipient")
    else:
        with pytest.raises(HTTPException):
            authorize_transition(current, target, actor, "sender", "recipient")


def test_input_validation():
    for payload in [
        {"full_name": "A", "email": "bad"},
        {"full_name": "Valid", "email": "a@example.com", "years_experience": -1},
        {"full_name": "Valid", "email": "a@example.com", "timezone": "Fake/Zone"},
    ]:
        with pytest.raises(ValidationError):
            Profile(**payload)
    with pytest.raises(ValidationError):
        RequestInput(recipient_id="invalid", title="a", description="short", request_type="unknown")


def test_runtime_guard():
    with pytest.raises(ValidationError):
        Settings(app_env="databricks", auth_mode="dev")
    with pytest.raises(ValidationError):
        Settings(app_env="databricks", auth_mode="databricks", db_mode="postgres")
    with pytest.raises(ValidationError):
        Settings(db_mode="lakebase", pghost="", pguser="", endpoint_name="")


def test_timezone_offsets_across_international_date_line():
    result = score_match(
        ["a"],
        {"a": "Expert"},
        True,
        "Pacific/Kiritimati",
        "Etc/GMT+12",
        True,
        datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    assert result["components"]["timezone"] == pytest.approx(10 * (1 - 2 / 12))
    assert 0 <= result["score"] <= 100
