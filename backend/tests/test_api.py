import uuid
from sqlalchemy import select
from backend.app.database import SessionLocal
from backend.app.models import Consultant
from backend.app.seed import seed

BEN = {"X-Dev-User": "ben@demo.koantek.com"}
MAYA = {"X-Dev-User": "maya@demo.koantek.com"}


def person(client, email):
    return next(
        c for c in client.get("/api/v1/consultants?page_size=100").json()["items"] if c["email"] == email
    )


def test_system(client):
    assert client.get("/health").json()["status"] == "healthy"
    assert client.get("/ready").status_code == 200
    assert client.get("/api/v1/config").json()["development_auth"]
    assert len(client.get("/api/v1/dev/accounts").json()) >= 6
    assert client.get("/api/v1/me", headers={"X-Dev-User": "fake@example.com"}).status_code == 401
    assert client.get("/api/v1/consultants/not-a-uuid").status_code == 422
    assert client.get("/api/v1/consultants/" + str(uuid.uuid4())).status_code == 404


def test_profile_and_security(client):
    me = client.get("/api/v1/me").json()
    payload = {k: v for k, v in me.items() if k not in ["id", "skills", "projects"]}
    payload["summary"] = "Integration persistence check"
    assert client.patch("/api/v1/consultants/" + me["id"], json=payload).status_code == 200
    assert client.get("/api/v1/me").json()["summary"] == payload["summary"]
    assert client.patch("/api/v1/consultants/" + me["id"], json=payload, headers=BEN).status_code == 403
    payload["email"] = "someone@example.com"
    assert client.patch("/api/v1/consultants/" + me["id"], json=payload).status_code == 422
    payload["years_experience"] = -1
    assert client.patch("/api/v1/consultants/" + me["id"], json=payload).status_code == 422


def test_creation_identity_and_duplicates(client):
    me = client.get("/api/v1/me").json()
    payload = {k: v for k, v in me.items() if k not in ["id", "skills", "projects"]}
    assert client.post("/api/v1/consultants", json=payload).status_code == 409
    payload["email"] = "outsider@example.com"
    assert client.post("/api/v1/consultants", json=payload).status_code == 403


def test_skills(client):
    me = client.get("/api/v1/me").json()
    name = "Test " + uuid.uuid4().hex[:8]
    s = client.post("/api/v1/skills", json={"name": name})
    assert s.status_code == 201
    assert client.post("/api/v1/skills", json={"name": name.lower()}).status_code == 409
    item = {"skill_id": s.json()["id"], "proficiency": "Advanced"}
    url = "/api/v1/consultants/" + me["id"] + "/skills"
    original = [{"skill_id": s["skill_id"], "proficiency": s["proficiency"]} for s in me["skills"]]
    assert client.put(url, json=original + [item]).status_code == 200
    assert any(s["name"] == name for s in client.get(url).json())
    assert client.put(url, json=[item, item]).status_code == 422
    assert client.put(url, json=[item], headers=BEN).status_code == 403
    assert client.put(url, json=[{"skill_id": str(uuid.uuid4()), "proficiency": "Expert"}]).status_code == 422
    assert client.put(url, json=original).status_code == 200


def test_project(client):
    skill = client.get("/api/v1/skills").json()[0]["id"]
    payload = {
        "name": "Test engagement",
        "domain": "Finance",
        "timezone": "UTC",
        "skill_ids": [skill],
        "assistance": "Architecture advice",
    }
    response = client.post("/api/v1/projects", json=payload)
    assert response.status_code == 201, response.text
    url = "/api/v1/projects/" + response.json()["id"]
    assert client.get(url).json()["skills"][0]["id"] == skill
    payload["status"] = "Completed"
    assert client.patch(url, json=payload).json()["status"] == "Completed"
    assert client.patch(url, json=payload, headers=BEN).status_code == 403
    assert client.get("/api/v1/projects?page_size=1").json()["total"] >= 6


def test_discovery_and_matching(client):
    result = client.get(
        "/api/v1/consultants?skill=Python&proficiency=Expert&available=true&domain=Finance"
    ).json()
    assert result["total"] >= 2
    for c in result["items"]:
        assert c["available"] and any(
            s["name"] == "Python" and s["proficiency"] == "Expert" for s in c["skills"]
        )
    assert client.get("/api/v1/consultants?q=Ben&timezone=Europe/London").json()["total"] == 1
    assert client.get("/api/v1/consultants?available=false").json()["total"] == 1
    a = client.get("/api/v1/consultants?page_size=1&page=1").json()
    b = client.get("/api/v1/consultants?page_size=1&page=2").json()
    assert a["items"][0]["id"] != b["items"][0]["id"]
    assert client.get("/api/v1/consultants?page=0").status_code == 422
    me = client.get("/api/v1/me").json()
    matches = client.post("/api/v1/matches", json={"skill_ids": [s["skill_id"] for s in me["skills"]]}).json()
    assert all(m["consultant"]["id"] != me["id"] for m in matches)
    assert [m["score"] for m in matches] == sorted([m["score"] for m in matches], reverse=True)
    assert all(m["explanation"] and 0 <= m["score"] <= 100 for m in matches)
    assert client.get("/api/v1/recommendations").status_code == 200
    d = client.get("/api/v1/dashboard/summary").json()
    assert d["total_consultants"] >= 6 and d["popular_skills"]


def make_request(client):
    ben = person(client, "ben@demo.koantek.com")
    payload = {
        "recipient_id": ben["id"],
        "title": "Review test architecture",
        "description": "Please review the integration architecture.",
        "request_type": "Technical Review",
    }
    response = client.post("/api/v1/requests", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_request_lifecycle(client):
    r = make_request(client)
    url = "/api/v1/requests/" + r["id"]
    assert client.get(url, headers=MAYA).status_code == 403
    assert client.patch(url + "/status", json={"status": "Accepted"}, headers=MAYA).status_code == 403
    assert client.patch(url + "/status", json={"status": "Accepted"}).status_code == 403
    assert client.patch(url + "/status", json={"status": "Completed"}, headers=BEN).status_code == 409
    assert client.patch(url + "/status", json={"status": "Accepted"}, headers=BEN).status_code == 200
    assert client.patch(url + "/status", json={"status": "Completed"}, headers=BEN).status_code == 200
    result = client.get(url).json()
    assert [a["status"] for a in result["activity"]] == ["Pending", "Accepted", "Completed"]
    assert client.patch(url + "/status", json={"status": "Cancelled"}).status_code == 409
    assert r["id"] in [r["id"] for r in client.get("/api/v1/requests/outgoing?page_size=100").json()["items"]]
    assert r["id"] in [
        r["id"] for r in client.get("/api/v1/requests/incoming?page_size=100", headers=BEN).json()["items"]
    ]


def test_decline_cancel_and_self(client):
    for target, headers in [("Declined", BEN), ("Cancelled", {}), ("Cancelled", BEN)]:
        r = make_request(client)
        assert (
            client.patch(
                "/api/v1/requests/" + r["id"] + "/status", json={"status": target}, headers=headers
            ).status_code
            == 200
        )
    r = make_request(client)
    client.patch("/api/v1/requests/" + r["id"] + "/status", json={"status": "Accepted"}, headers=BEN)
    assert (
        client.patch("/api/v1/requests/" + r["id"] + "/status", json={"status": "Cancelled"}).status_code
        == 200
    )
    me = client.get("/api/v1/me").json()
    assert (
        client.post(
            "/api/v1/requests",
            json={
                "recipient_id": me["id"],
                "title": "Self request",
                "description": "Should not be allowed",
                "request_type": "Knowledge Sharing",
            },
        ).status_code
        == 422
    )


def test_seed_idempotence():
    seed()
    with SessionLocal() as db:
        before = len(list(db.scalars(select(Consultant))))
    seed()
    with SessionLocal() as db:
        assert len(list(db.scalars(select(Consultant)))) == before


def test_database_constraints():
    import pytest
    from sqlalchemy.exc import IntegrityError
    from backend.app.models import Skill, ConsultantSkill, CollaborationRequest

    with SessionLocal() as db:
        c = db.scalar(select(Consultant))
        existing = db.scalar(select(Skill))
        cases = [
            Skill(name=existing.name.swapcase()),
            ConsultantSkill(consultant_id=c.id, skill_id=uuid.uuid4(), proficiency="Expert"),
            CollaborationRequest(
                sender_id=c.id,
                recipient_id=c.id,
                title="Invalid self",
                description="Constraint test",
                request_type="Knowledge Sharing",
            ),
        ]
        for value in cases:
            with pytest.raises(IntegrityError):
                with db.begin_nested():
                    db.add(value)
                    db.flush()


def test_new_profile_creation(client):
    email = f"test-{uuid.uuid4().hex}@example.com"
    response = client.post(
        "/api/v1/consultants",
        headers={"X-Dev-User": email},
        json={"full_name": "Temporary Consultant", "email": email},
    )
    assert response.status_code == 201
    with SessionLocal.begin() as db:
        c = db.get(Consultant, uuid.UUID(response.json()["id"]))
        db.delete(c)


def test_database_failure_is_safe(client):
    from backend.app.main import app
    from backend.app.database import get_db
    from sqlalchemy.exc import OperationalError
    from unittest.mock import MagicMock

    def failing_db():
        db = MagicMock()
        db.execute.side_effect = OperationalError("secret SQL", {}, Exception("secret credential"))
        yield db

    app.dependency_overrides[get_db] = failing_db
    try:
        response = client.get("/ready")
        assert response.status_code == 503
        assert "secret" not in response.text
        assert response.json()["error"]["message"] == "Database temporarily unavailable"
    finally:
        app.dependency_overrides.clear()
