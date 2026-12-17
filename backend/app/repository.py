from fastapi import HTTPException
from sqlalchemy import select
from .models import Skill


def get_or_404(db, model, identity):
    item = db.get(model, identity)
    if item is None:
        raise HTTPException(404, "Resource not found")
    return item


def resolve_skills(db, ids):
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "Duplicate skills are not allowed")
    items = list(db.scalars(select(Skill).where(Skill.id.in_(ids))))
    if len(items) != len(ids):
        raise HTTPException(422, "Unknown skill")
    return items
