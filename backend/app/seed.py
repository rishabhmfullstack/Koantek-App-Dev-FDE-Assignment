from sqlalchemy import select
from .database import SessionLocal
from .models import Consultant, Skill, ConsultantSkill, Project, CollaborationRequest, RequestActivity


def seed():
    with SessionLocal.begin() as db:
        names = [
            "Python",
            "FastAPI",
            "React",
            "Databricks",
            "Apache Spark",
            "PySpark",
            "SQL",
            "Lakehouse",
            "Delta Lake",
            "Machine Learning",
            "Generative AI",
            "RAG",
            "AWS",
            "Azure",
            "Data Engineering",
        ]
        for name in names:
            if not db.scalar(select(Skill).where(Skill.name == name)):
                db.add(Skill(name=name))
        db.flush()
        skills = {s.name: s for s in db.scalars(select(Skill))}
        profiles = [
            (
                "Asha Rao",
                "asha",
                "Data Engineer",
                "Asia/Kolkata",
                True,
                ["Python", "SQL", "Databricks"],
                "Finance",
            ),
            (
                "Ben Carter",
                "ben",
                "Platform Architect",
                "Europe/London",
                True,
                ["Python", "FastAPI", "AWS", "Databricks"],
                "Finance",
            ),
            (
                "Maya Chen",
                "maya",
                "Frontend Engineer",
                "America/New_York",
                True,
                ["React", "FastAPI", "SQL"],
                "Healthcare",
            ),
            (
                "Diego Silva",
                "diego",
                "ML Engineer",
                "America/Sao_Paulo",
                False,
                ["Machine Learning", "Python", "RAG"],
                "Retail",
            ),
            (
                "Leena Shah",
                "leena",
                "Analytics Architect",
                "Asia/Kolkata",
                True,
                ["Databricks", "Delta Lake", "PySpark", "SQL"],
                "Finance",
            ),
            (
                "Noah Wilson",
                "noah",
                "Cloud Engineer",
                "Australia/Sydney",
                True,
                ["Azure", "AWS", "Data Engineering"],
                "Healthcare",
            ),
        ]
        for name, email, title, tz, available, expertise, domain in profiles:
            address = email + "@demo.koantek.com"
            if db.scalar(select(Consultant).where(Consultant.email == address)):
                continue
            c = Consultant(
                full_name=name,
                email=address,
                job_title=title,
                timezone=tz,
                available=available,
                summary=f"{title} helping teams build dependable systems and share practical knowledge.",
                years_experience=8,
                skills=[
                    ConsultantSkill(skill=skills[n], proficiency="Expert" if i == 0 else "Advanced")
                    for i, n in enumerate(expertise)
                ],
            )
            db.add(c)
            db.flush()
            db.add(
                Project(
                    owner_id=c.id,
                    name=f"{domain} knowledge platform",
                    domain=domain,
                    description="Fictional demonstration engagement. No client information.",
                    timezone=tz,
                    assistance="Peer review of architecture and delivery patterns",
                    members=[c],
                    skills=[skills[n] for n in expertise],
                )
            )
        db.flush()
        asha = db.scalar(select(Consultant).where(Consultant.email == "asha@demo.koantek.com"))
        ben = db.scalar(select(Consultant).where(Consultant.email == "ben@demo.koantek.com"))
        if not db.scalar(
            select(CollaborationRequest).where(CollaborationRequest.title == "Review ingestion architecture")
        ):
            db.add(
                CollaborationRequest(
                    sender_id=asha.id,
                    recipient_id=ben.id,
                    title="Review ingestion architecture",
                    description="Please review retry and schema evolution patterns for our fictional platform.",
                    request_type="Technical Review",
                    skills=[skills["Python"]],
                    activity=[RequestActivity(actor_id=asha.id, status="Pending")],
                )
            )


if __name__ == "__main__":
    seed()
    print("Seed completed (idempotent).")
