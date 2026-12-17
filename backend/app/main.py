import json
import logging
import time
import uuid
from pathlib import Path
from typing import Annotated
from fastapi import FastAPI, APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func, or_, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from .config import settings
from .database import get_db
from .models import Consultant, Skill, ConsultantSkill, Project, CollaborationRequest, RequestActivity
from .schemas import (
    Profile,
    SkillInput,
    SkillAssociation,
    ProjectInput,
    MatchInput,
    RequestInput,
    StatusInput,
)
from .schemas import ConsultantOut, SkillOut, ExpertiseOut, ProjectOut, RequestOut, MatchOut, Paged
from .auth import current_user, owner, verified_email
from .repository import get_or_404, resolve_skills
from .services import score_match, authorize_transition

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("koantek")
app = FastAPI(title="Koantek Skill & Knowledge Matchmaker", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PATCH", "PUT"],
    allow_headers=["Content-Type", "X-Dev-User"],
)


@app.middleware("http")
async def audit(request, call_next):
    started = time.monotonic()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' http://localhost:8000"
    )
    log.info(
        json.dumps(
            {
                "event": "http",
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.monotonic() - started) * 1000),
            }
        )
    )
    return response


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"error": {"message": exc.detail}})


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "message": "Validation failed",
                "details": [
                    {"field": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in exc.errors()
                ],
            }
        },
    )


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse(status_code=409, content={"error": {"message": "Duplicate or conflicting data"}})


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    log.error(json.dumps({"event": "database_error", "type": type(exc).__name__}))
    return JSONResponse(status_code=503, content={"error": {"message": "Database temporarily unavailable"}})


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/ready")
def ready(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    db.execute(select(Consultant.id).limit(1))
    return {"status": "ready"}


api = APIRouter(prefix="/api/v1", dependencies=[Depends(verified_email)])
Id = uuid.UUID
Page = Annotated[int, Query(ge=1)]
Size = Annotated[int, Query(ge=1, le=100)]


def skill_out(s):
    return {"id": s.id, "name": s.name}


def project_out(p):
    return {
        **{
            k: getattr(p, k)
            for k in ["id", "owner_id", "name", "domain", "description", "status", "timezone", "assistance"]
        },
        "skills": [skill_out(s) for s in p.skills],
    }


def consultant_out(c):
    return {
        **{
            k: getattr(c, k)
            for k in [
                "id",
                "full_name",
                "email",
                "job_title",
                "summary",
                "years_experience",
                "timezone",
                "available",
            ]
        },
        "skills": [
            {"skill_id": s.skill_id, "name": s.skill.name, "proficiency": s.proficiency} for s in c.skills
        ],
        "projects": [project_out(p) for p in c.projects],
    }


def request_out(r, db):
    return {
        **{
            k: getattr(r, k)
            for k in [
                "id",
                "sender_id",
                "recipient_id",
                "title",
                "description",
                "request_type",
                "priority",
                "preferred_date",
                "status",
                "created_at",
                "updated_at",
            ]
        },
        "sender_name": db.get(Consultant, r.sender_id).full_name,
        "recipient_name": db.get(Consultant, r.recipient_id).full_name,
        "skills": [skill_out(s) for s in r.skills],
        "activity": [
            {"id": a.id, "actor_id": a.actor_id, "status": a.status, "created_at": a.created_at}
            for a in r.activity
        ],
    }


@api.get("/config")
def config():
    return {"development_auth": settings.auth_mode == "dev"}


@api.get("/dev/accounts")
def accounts(db=Depends(get_db)):
    if settings.auth_mode != "dev":
        raise HTTPException(404, "Not found")
    return [
        {"email": c.email, "full_name": c.full_name}
        for c in db.scalars(select(Consultant).order_by(Consultant.email))
    ]


@api.get("/me", response_model=ConsultantOut)
def me(user=Depends(current_user)):
    return consultant_out(user)


@api.get("/consultants", response_model=Paged[ConsultantOut])
def consultants(
    q: str = Query("", max_length=120),
    skill: str = Query("", max_length=80),
    proficiency: str | None = Query(None, pattern="^(Beginner|Intermediate|Advanced|Expert)$"),
    domain: str = Query("", max_length=80),
    available: bool | None = None,
    timezone: str = Query("", max_length=80),
    page: Page = 1,
    page_size: Size = 12,
    db=Depends(get_db),
):
    stmt = select(Consultant)
    if q:
        stmt = stmt.where(Consultant.full_name.ilike(f"%{q}%"))
    if skill or proficiency:
        conditions = []
        if skill:
            conditions.append(ConsultantSkill.skill.has(Skill.name.ilike(f"%{skill}%")))
        if proficiency:
            conditions.append(ConsultantSkill.proficiency == proficiency)
        stmt = stmt.where(Consultant.skills.any(__import__("sqlalchemy").and_(*conditions)))
    if domain:
        stmt = stmt.where(Consultant.projects.any(Project.domain.ilike(f"%{domain}%")))
    if available is not None:
        stmt = stmt.where(Consultant.available == available)
    if timezone:
        stmt = stmt.where(Consultant.timezone == timezone)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(Consultant.full_name, Consultant.id).offset((page - 1) * page_size).limit(page_size)
    )
    return {"items": [consultant_out(c) for c in rows], "total": total, "page": page, "page_size": page_size}


@api.post("/consultants", status_code=201, response_model=ConsultantOut)
def create_consultant(data: Profile, db=Depends(get_db), email=Depends(verified_email)):
    if str(data.email) != email:
        raise HTTPException(403, "Profile email must match verified identity")
    c = Consultant(**data.model_dump())
    db.add(c)
    db.flush()
    return consultant_out(c)


@api.get("/consultants/{identity}", response_model=ConsultantOut)
def consultant(identity: Id, db=Depends(get_db)):
    return consultant_out(get_or_404(db, Consultant, identity))


@api.patch("/consultants/{identity}", response_model=ConsultantOut)
def update_consultant(identity: Id, data: Profile, db=Depends(get_db), user=Depends(current_user)):
    owner(user, identity)
    if str(data.email) != user.email:
        raise HTTPException(422, "Email is controlled by your authenticated identity")
    for k, v in data.model_dump().items():
        setattr(user, k, v)
    db.flush()
    return consultant_out(user)


@api.get("/skills", response_model=list[SkillOut])
def skills(db=Depends(get_db)):
    return [skill_out(s) for s in db.scalars(select(Skill).order_by(Skill.name))]


@api.post("/skills", status_code=201, response_model=SkillOut)
def create_skill(data: SkillInput, db=Depends(get_db)):
    if db.scalar(select(Skill).where(func.lower(Skill.name) == data.name.lower())):
        raise HTTPException(409, "Skill already exists")
    s = Skill(name=data.name)
    db.add(s)
    db.flush()
    return skill_out(s)


@api.get("/consultants/{identity}/skills", response_model=list[ExpertiseOut])
def get_skills(identity: Id, db=Depends(get_db)):
    return consultant_out(get_or_404(db, Consultant, identity))["skills"]


@api.put("/consultants/{identity}/skills", response_model=list[ExpertiseOut])
def put_skills(identity: Id, data: list[SkillAssociation], db=Depends(get_db), user=Depends(current_user)):
    owner(user, identity)
    resolve_skills(db, [s.skill_id for s in data])
    user.skills.clear()
    db.flush()
    user.skills = [ConsultantSkill(**s.model_dump()) for s in data]
    db.flush()
    db.refresh(user)
    return consultant_out(user)["skills"]


@api.get("/projects", response_model=Paged[ProjectOut])
def projects(page: Page = 1, page_size: Size = 20, db=Depends(get_db)):
    return {
        "items": [
            project_out(p)
            for p in db.scalars(
                select(Project)
                .order_by(Project.created_at.desc(), Project.id)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ],
        "total": db.scalar(select(func.count(Project.id))),
        "page": page,
        "page_size": page_size,
    }


@api.post("/projects", status_code=201, response_model=ProjectOut)
def create_project(data: ProjectInput, db=Depends(get_db), user=Depends(current_user)):
    p = Project(
        **data.model_dump(exclude={"skill_ids"}),
        owner_id=user.id,
        skills=resolve_skills(db, data.skill_ids),
        members=[user],
    )
    db.add(p)
    db.flush()
    return project_out(p)


@api.get("/projects/{identity}", response_model=ProjectOut)
def project(identity: Id, db=Depends(get_db)):
    return project_out(get_or_404(db, Project, identity))


@api.patch("/projects/{identity}", response_model=ProjectOut)
def update_project(identity: Id, data: ProjectInput, db=Depends(get_db), user=Depends(current_user)):
    p = get_or_404(db, Project, identity)
    owner(user, p.owner_id)
    p.skills = resolve_skills(db, data.skill_ids)
    for k, v in data.model_dump(exclude={"skill_ids"}).items():
        setattr(p, k, v)
    db.flush()
    return project_out(p)


def find_matches(data, user, db):
    required = data.skill_ids or [s.skill_id for s in user.skills]
    resolve_skills(db, required)
    domain = data.domain or next((p.domain for p in user.projects if p.status == "Active"), None)
    results = []
    for c in db.scalars(select(Consultant).where(Consultant.id != user.id)):
        result = score_match(
            required,
            {s.skill_id: s.proficiency for s in c.skills},
            c.available,
            data.timezone or user.timezone,
            c.timezone,
            bool(
                domain
                and any(p.domain.lower() == domain.lower() and p.status == "Active" for p in c.projects)
            ),
        )
        results.append({"consultant": consultant_out(c), **result})
    return sorted(results, key=lambda r: (-r["score"], str(r["consultant"]["id"])))


@api.post("/matches", response_model=list[MatchOut])
def matches(data: MatchInput, db=Depends(get_db), user=Depends(current_user)):
    return find_matches(data, user, db)


@api.get("/recommendations", response_model=list[MatchOut])
def recommendations(db=Depends(get_db), user=Depends(current_user)):
    return find_matches(MatchInput(), user, db)[:6]


@api.post("/requests", status_code=201, response_model=RequestOut)
def create_request(data: RequestInput, db=Depends(get_db), user=Depends(current_user)):
    if data.recipient_id == user.id:
        raise HTTPException(422, "You cannot request yourself")
    get_or_404(db, Consultant, data.recipient_id)
    r = CollaborationRequest(
        **data.model_dump(exclude={"skill_ids"}),
        sender_id=user.id,
        skills=resolve_skills(db, data.skill_ids),
        activity=[RequestActivity(actor_id=user.id, status="Pending")],
    )
    db.add(r)
    db.flush()
    return request_out(r, db)


def list_requests(direction, page, page_size, db, user):
    condition = (
        CollaborationRequest.recipient_id == user.id
        if direction == "incoming"
        else CollaborationRequest.sender_id == user.id
    )
    stmt = select(CollaborationRequest).where(condition)
    return {
        "items": [
            request_out(r, db)
            for r in db.scalars(
                stmt.order_by(CollaborationRequest.created_at.desc(), CollaborationRequest.id)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ],
        "total": db.scalar(select(func.count()).select_from(stmt.subquery())),
        "page": page,
        "page_size": page_size,
    }


@api.get("/requests/incoming", response_model=Paged[RequestOut])
def incoming(page: Page = 1, page_size: Size = 20, db=Depends(get_db), user=Depends(current_user)):
    return list_requests("incoming", page, page_size, db, user)


@api.get("/requests/outgoing", response_model=Paged[RequestOut])
def outgoing(page: Page = 1, page_size: Size = 20, db=Depends(get_db), user=Depends(current_user)):
    return list_requests("outgoing", page, page_size, db, user)


def participant(r, user):
    if user.id not in (r.sender_id, r.recipient_id):
        raise HTTPException(403, "Only participants can access this request")


@api.get("/requests/{identity}", response_model=RequestOut)
def request_detail(identity: Id, db=Depends(get_db), user=Depends(current_user)):
    r = get_or_404(db, CollaborationRequest, identity)
    participant(r, user)
    return request_out(r, db)


@api.patch("/requests/{identity}/status", response_model=RequestOut)
def status(identity: Id, data: StatusInput, db=Depends(get_db), user=Depends(current_user)):
    r = db.scalar(select(CollaborationRequest).where(CollaborationRequest.id == identity).with_for_update())
    if not r:
        raise HTTPException(404, "Request not found")
    authorize_transition(r.status, data.status, user.id, r.sender_id, r.recipient_id)
    r.status = data.status
    r.activity.append(RequestActivity(actor_id=user.id, status=data.status))
    db.flush()
    return request_out(r, db)


@api.get("/dashboard/summary")
def dashboard(db=Depends(get_db), user=Depends(current_user)):
    personal = or_(CollaborationRequest.sender_id == user.id, CollaborationRequest.recipient_id == user.id)
    popular = db.execute(
        select(Skill.name, func.count(ConsultantSkill.consultant_id).label("count"))
        .join(ConsultantSkill)
        .group_by(Skill.id)
        .order_by(func.count(ConsultantSkill.consultant_id).desc(), Skill.name)
        .limit(6)
    ).all()
    return {
        "total_consultants": db.scalar(select(func.count(Consultant.id))),
        "total_skills": db.scalar(select(func.count(Skill.id))),
        "active_engagements": db.scalar(select(func.count(Project.id)).where(Project.status == "Active")),
        "pending_requests": db.scalar(
            select(func.count(CollaborationRequest.id)).where(
                personal, CollaborationRequest.status == "Pending"
            )
        ),
        "popular_skills": [{"name": n, "count": c} for n, c in popular],
        "recommendations": find_matches(MatchInput(), user, db)[:3],
        "recent_activity": [
            request_out(r, db)
            for r in db.scalars(
                select(CollaborationRequest)
                .where(personal)
                .order_by(CollaborationRequest.updated_at.desc())
                .limit(5)
            )
        ],
    }


app.include_router(api)
static_candidates = [
    Path.cwd() / "frontend" / "dist",
    Path(__file__).absolute().parents[2] / "frontend" / "dist",
    Path(__file__).resolve().parents[2] / "frontend" / "dist",
]
static_dir = next((p for p in static_candidates if (p / "index.html").is_file()), static_candidates[0])
log.info(
    json.dumps(
        {
            "event": "frontend_assets",
            "cwd": str(Path.cwd()),
            "candidates": [
                {"path": str(p), "exists": (p / "index.html").is_file()} for p in static_candidates
            ],
        }
    )
)
if settings.app_env == "databricks" and not (static_dir / "index.html").is_file():
    raise RuntimeError("Compiled frontend is missing from the deployed application")
if (static_dir / "assets").exists():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path == "api" or path.startswith("api/") or path.startswith("assets/"):
        raise HTTPException(404, "Not found")
    if (static_dir / "index.html").exists():
        return FileResponse(static_dir / "index.html")
    raise HTTPException(404, "Frontend build unavailable; use Vite during development")
