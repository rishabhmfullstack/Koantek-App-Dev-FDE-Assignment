import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, ForeignKey, CheckConstraint, DateTime, Table, Column, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


def now():
    return datetime.now(timezone.utc)


class Identity:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)


class Timestamp:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


project_members = Table(
    "project_members",
    Base.metadata,
    Column("project_id", ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("consultant_id", ForeignKey("consultants.id", ondelete="CASCADE"), primary_key=True, index=True),
)
project_skills = Table(
    "project_skills",
    Base.metadata,
    Column("project_id", ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("skill_id", ForeignKey("skills.id"), primary_key=True, index=True),
)
request_skills = Table(
    "request_skills",
    Base.metadata,
    Column("request_id", ForeignKey("collaboration_requests.id", ondelete="CASCADE"), primary_key=True),
    Column("skill_id", ForeignKey("skills.id"), primary_key=True, index=True),
)


class Consultant(Identity, Timestamp, Base):
    __tablename__ = "consultants"
    full_name: Mapped[str] = mapped_column(String(120), index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    job_title: Mapped[str] = mapped_column(String(120), default="Consultant")
    summary: Mapped[str] = mapped_column(Text, default="")
    years_experience: Mapped[int] = mapped_column(default=0)
    timezone: Mapped[str] = mapped_column(String(80), default="UTC", index=True)
    available: Mapped[bool] = mapped_column(default=True, index=True)
    skills: Mapped[list["ConsultantSkill"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    projects: Mapped[list["Project"]] = relationship(
        secondary=project_members, back_populates="members", lazy="selectin"
    )
    __table_args__ = (CheckConstraint("years_experience >= 0 AND years_experience <= 70"),)


class Skill(Identity, Base):
    __tablename__ = "skills"
    name: Mapped[str] = mapped_column(String(80), unique=True)
    __table_args__ = (Index("uq_skills_name_lower", func.lower(name), unique=True),)


class ConsultantSkill(Base):
    __tablename__ = "consultant_skills"
    consultant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("consultants.id", ondelete="CASCADE"), primary_key=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("skills.id"), primary_key=True, index=True)
    proficiency: Mapped[str] = mapped_column(String(20))
    skill: Mapped[Skill] = relationship(lazy="joined")
    __table_args__ = (CheckConstraint("proficiency IN ('Beginner','Intermediate','Advanced','Expert')"),)


class Project(Identity, Timestamp, Base):
    __tablename__ = "projects"
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consultants.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    domain: Mapped[str] = mapped_column(String(80), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="Active", index=True)
    timezone: Mapped[str] = mapped_column(String(80), default="UTC")
    assistance: Mapped[str] = mapped_column(Text, default="")
    members: Mapped[list[Consultant]] = relationship(secondary=project_members, back_populates="projects")
    skills: Mapped[list[Skill]] = relationship(secondary=project_skills, lazy="selectin")
    __table_args__ = (CheckConstraint("status IN ('Active','Completed','On Hold')"),)


class CollaborationRequest(Identity, Timestamp, Base):
    __tablename__ = "collaboration_requests"
    sender_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consultants.id"), index=True)
    recipient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consultants.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    request_type: Mapped[str] = mapped_column(String(40))
    priority: Mapped[str] = mapped_column(String(10), default="Normal")
    preferred_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="Pending", index=True)
    skills: Mapped[list[Skill]] = relationship(secondary=request_skills, lazy="selectin")
    activity: Mapped[list["RequestActivity"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="RequestActivity.created_at"
    )
    __table_args__ = (
        CheckConstraint("sender_id != recipient_id"),
        CheckConstraint("status IN ('Pending','Accepted','Completed','Declined','Cancelled')"),
        CheckConstraint("priority IN ('Low','Normal','High')"),
        CheckConstraint(
            "request_type IN ('Knowledge Sharing','Technical Review','Architecture Discussion','Troubleshooting Assistance')"
        ),
    )


class RequestActivity(Identity, Base):
    __tablename__ = "request_activity"
    request_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("collaboration_requests.id", ondelete="CASCADE"), index=True
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consultants.id"), index=True)
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
