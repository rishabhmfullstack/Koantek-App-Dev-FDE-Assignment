import os
import uuid
import logging
import json
from fastapi import Depends, HTTPException, Request
import httpx
from sqlalchemy import select
from .config import settings
from .database import get_db
from .models import Consultant


def verified_email(request: Request):
    if settings.auth_mode == "dev":
        email = request.headers.get("x-dev-user", "asha@demo.koantek.com")
        return email.lower()
    token = request.headers.get("x-forwarded-access-token")
    host = os.getenv("DATABRICKS_HOST", "")
    if not token or not host.startswith("https://"):
        logging.getLogger("koantek").warning(
            json.dumps(
                {
                    "event": "identity_configuration",
                    "forwarded_token_present": bool(token),
                    "workspace_host_present": bool(host),
                    "workspace_host_https": host.startswith("https://"),
                }
            )
        )
        raise HTTPException(401, "Databricks user authorization is required")
    # Validate the bearer token against the fixed workspace, never trust email headers.
    try:
        with httpx.Client(timeout=10) as client:
            response = client.get(
                host.rstrip("/") + "/api/2.0/preview/scim/v2/Me", headers={"Authorization": f"Bearer {token}"}
            )
        response.raise_for_status()
        return response.json()["userName"].lower()
    except (httpx.HTTPError, KeyError, ValueError):
        raise HTTPException(401, "Unable to verify workspace identity")


def current_user(request: Request, db=Depends(get_db), email=Depends(verified_email)):
    user = db.scalar(select(Consultant).where(Consultant.email == email))
    if not user:
        if settings.auth_mode == "dev":
            raise HTTPException(401, "Unknown development account")
        user = Consultant(id=uuid.uuid4(), email=email, full_name=email.split("@")[0])
        db.add(user)
        db.flush()
    return user


def owner(actor, identity):
    if actor.id != identity:
        raise HTTPException(403, "You may only modify your own resources")
