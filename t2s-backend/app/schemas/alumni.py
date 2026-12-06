from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import (
    CareerGuidanceStatus,
    CareerGuidanceTopic,
    MentorshipStatus,
    StudentPortfolioRecordType,
)


class GuidanceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1, max_length=10000)
    topic: CareerGuidanceTopic

    @field_validator("title", "content")
    @classmethod
    def require_non_whitespace(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must contain non-whitespace characters.")
        return value


class GuidanceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=160)
    content: str | None = Field(default=None, min_length=1, max_length=10000)
    topic: CareerGuidanceTopic | None = None

    @field_validator("title", "content")
    @classmethod
    def require_non_whitespace(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("This field must contain non-whitespace characters.")
        return value


class GuidanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    alumni_id: UUID
    alumni_name: str
    title: str
    content: str
    topic: CareerGuidanceTopic
    status: CareerGuidanceStatus
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime


class MentorshipRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alumni_id: UUID
    message: str = Field(min_length=1, max_length=3000)

    @field_validator("message")
    @classmethod
    def require_non_whitespace(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must contain non-whitespace characters.")
        return value


class MentorshipRequestRead(BaseModel):
    id: UUID
    student_id: UUID
    student_name: str
    alumni_id: UUID
    alumni_name: str
    message: str
    response: str | None
    status: MentorshipStatus
    responded_at: datetime | None
    created_at: datetime
    updated_at: datetime


class MentorRead(BaseModel):
    user_id: UUID
    full_name: str
    department: str | None
    graduation_program: str | None
    graduation_year: int | None
    current_professional_field: str | None
    job_title: str | None
    company: str | None
    expertise: str | None
    skills: list[str] = Field(default_factory=list)
    bio: str | None


class AlumniDashboardStats(BaseModel):
    total_opportunities: int
    active_opportunities: int
    mentorship_requests: int
    pending_requests: int
    published_guidance: int


class LeaderboardEntry(BaseModel):
    user_id: UUID
    full_name: str
    department: str | None
    graduation_year: int | None
    cgpa: float | None
    rank: int
    skill_activity_score: int
    skill_count: int
    project_count: int
    achievement_count: int
    course_count: int
    activity_count: int
    skills: list[str] = Field(default_factory=list)


class LeaderboardResponse(BaseModel):
    ranking: str
    page: int
    limit: int
    total: int
    top_three: list[LeaderboardEntry]
    entries: list[LeaderboardEntry]


class StudentProjectRead(BaseModel):
    id: UUID
    title: str
    description: str | None
    project_type: str | None
    status: str


class StudentPortfolioRecordRead(BaseModel):
    id: UUID
    record_type: StudentPortfolioRecordType
    title: str
    description: str | None
    source: str | None
    status: str | None
    occurred_at: datetime | None


class StudentLeaderboardProfile(BaseModel):
    user_id: UUID
    full_name: str
    department: str | None
    graduation_year: int | None
    academic_year: int | None
    semester: str | None
    cgpa: float | None
    bio: str | None
    skills: list[str]
    projects: list[StudentProjectRead]
    achievements: list[StudentPortfolioRecordRead]
    courses: list[StudentPortfolioRecordRead]
    activities: list[StudentPortfolioRecordRead]
    academic_rank: int | None
    skill_activity_rank: int | None
    skill_activity_score: int
