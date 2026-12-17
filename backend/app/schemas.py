from datetime import datetime
from typing import Literal, Annotated, Generic, TypeVar
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pydantic import BaseModel, ConfigDict, Field, EmailStr, field_validator

Proficiency = Literal["Beginner", "Intermediate", "Advanced", "Expert"]
Status = Literal["Pending", "Accepted", "Completed", "Declined", "Cancelled"]
Name = Annotated[str, Field(min_length=2, max_length=120)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Profile(Input):
    full_name: Name
    email: EmailStr
    job_title: Name = "Consultant"
    summary: str = Field(default="", max_length=4000)
    years_experience: int = Field(default=0, ge=0, le=70)
    timezone: str = "UTC"
    available: bool = True

    @field_validator("email")
    @classmethod
    def email_lower(cls, value):
        return value.lower()

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value):
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise ValueError("Use an IANA time zone, e.g. Asia/Kolkata")
        return value


class SkillInput(Input):
    name: Annotated[str, Field(min_length=1, max_length=80)]


class SkillAssociation(Input):
    skill_id: UUID
    proficiency: Proficiency


class ProjectInput(Input):
    name: Annotated[str, Field(min_length=2, max_length=160)]
    domain: Annotated[str, Field(min_length=2, max_length=80)]
    description: str = Field(default="", max_length=4000)
    status: Literal["Active", "Completed", "On Hold"] = "Active"
    timezone: str = "UTC"
    assistance: str = Field(default="", max_length=4000)
    skill_ids: list[UUID] = Field(default_factory=list, max_length=100)
    _tz = field_validator("timezone")(Profile.valid_timezone.__func__)


class MatchInput(Input):
    skill_ids: list[UUID] = Field(default_factory=list, max_length=100)
    timezone: str | None = None
    domain: str | None = Field(default=None, max_length=80)
    _tz = field_validator("timezone")(lambda v: Profile.valid_timezone(v) if v else v)


class RequestInput(Input):
    recipient_id: UUID
    title: Annotated[str, Field(min_length=3, max_length=160)]
    description: Annotated[str, Field(min_length=10, max_length=4000)]
    request_type: Literal[
        "Knowledge Sharing", "Technical Review", "Architecture Discussion", "Troubleshooting Assistance"
    ]
    priority: Literal["Low", "Normal", "High"] = "Normal"
    preferred_date: datetime | None = None
    skill_ids: list[UUID] = Field(default_factory=list, max_length=100)

    @field_validator("preferred_date")
    @classmethod
    def aware(cls, value):
        if value and value.tzinfo is None:
            raise ValueError("Date must include a time zone")
        return value


class StatusInput(Input):
    status: Status


# Explicit output contracts also populate generated OpenAPI documentation.
T = TypeVar("T")


class SkillOut(BaseModel):
    id: UUID
    name: str


class ExpertiseOut(SkillAssociation):
    name: str


class ProjectOut(BaseModel):
    id: UUID
    owner_id: UUID
    name: str
    domain: str
    description: str
    status: str
    timezone: str
    assistance: str
    skills: list[SkillOut]


class ConsultantOut(Profile):
    id: UUID
    skills: list[ExpertiseOut]
    projects: list[ProjectOut]


class Paged(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class ActivityOut(BaseModel):
    id: UUID
    actor_id: UUID
    status: Status
    created_at: datetime


class RequestOut(BaseModel):
    id: UUID
    sender_id: UUID
    recipient_id: UUID
    sender_name: str
    recipient_name: str
    title: str
    description: str
    request_type: str
    priority: str
    preferred_date: datetime | None
    status: Status
    created_at: datetime
    updated_at: datetime
    skills: list[SkillOut]
    activity: list[ActivityOut]


class MatchOut(BaseModel):
    consultant: ConsultantOut
    score: float = Field(ge=0, le=100)
    matching_skill_ids: list[UUID]
    components: dict[str, float]
    explanation: str
