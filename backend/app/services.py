from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from fastapi import HTTPException

LEVELS = {"Beginner": 1, "Intermediate": 2, "Advanced": 3, "Expert": 4}


def score_match(required, skills, available, source_tz, target_tz, domain_match, at=None):
    required = set(required)
    overlap = sorted(required & skills.keys(), key=str)
    coverage = len(overlap) / len(required) if required else 0
    proficiency = sum(LEVELS[skills[s]] / 4 for s in overlap) / len(required) if required else 0
    compatibility = 0.0
    if source_tz and target_tz:
        instant = at or datetime.now(timezone.utc)
        a = instant.astimezone(ZoneInfo(source_tz)).utcoffset().total_seconds() / 3600
        b = instant.astimezone(ZoneInfo(target_tz)).utcoffset().total_seconds() / 3600
        difference = abs(a - b) % 24
        distance = min(difference, 24 - difference)
        compatibility = max(0, 1 - distance / 12)
    components = {
        "skill_overlap": 50 * coverage,
        "proficiency": 20 * proficiency,
        "availability": 15 * bool(available),
        "timezone": 10 * compatibility,
        "domain": 5 * bool(domain_match),
    }
    total = round(sum(components.values()), 2)
    return {
        "score": total,
        "matching_skill_ids": overlap,
        "components": components,
        "explanation": f"{len(overlap)}/{len(required)} required skills; proficiency {components['proficiency']:.1f}/20; "
        f"{'available' if available else 'unavailable'}; time zone {components['timezone']:.1f}/10; "
        f"domain {components['domain']:.0f}/5.",
    }


def authorize_transition(current, target, actor, sender, recipient):
    if actor not in (sender, recipient):
        raise HTTPException(403, "Only participants can update this request")
    allowed = {"Pending": {"Accepted", "Declined", "Cancelled"}, "Accepted": {"Completed", "Cancelled"}}
    if target not in allowed.get(current, set()):
        raise HTTPException(409, "Invalid request status transition")
    if target in {"Accepted", "Declined", "Completed"} and actor != recipient:
        raise HTTPException(403, "Only the requested consultant can perform this action")
