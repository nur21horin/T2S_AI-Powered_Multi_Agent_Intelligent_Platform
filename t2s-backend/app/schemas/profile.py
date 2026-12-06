from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, model_validator
from app.schemas.project import ProjectRead


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    department: str | None = Field(default=None, max_length=120)
    headline: str | None = Field(default=None, max_length=180)
    university: str | None = Field(default=None, max_length=180)
    location: str | None = Field(default=None, max_length=120)
    profile_picture_url: AnyHttpUrl | None = None
    cover_image_url: AnyHttpUrl | None = None
    degree: str | None = Field(default=None, max_length=120)
    major: str | None = Field(default=None, max_length=120)
    start_year: int | None = Field(default=None, ge=1900, le=2200)
    academic_year: int | None = Field(default=None, ge=1, le=20)
    semester: str | None = Field(default=None, max_length=60)
    graduation_year: int | None = Field(default=None, ge=1900, le=2200)
    cgpa: float | None = Field(default=None, ge=0, le=4)
    career_goals: str | None = Field(default=None, max_length=5000)
    orcid_url: AnyHttpUrl | None = None
    google_scholar_url: AnyHttpUrl | None = None
    leaderboard_visible: bool | None = None
    profile_public: bool | None = None
    education_public: bool | None = None
    cgpa_public: bool | None = None
    skills_public: bool | None = None
    experience_public: bool | None = None
    projects_public: bool | None = None
    publications_public: bool | None = None
    records_public: bool | None = None
    technical_background: str | None = Field(default=None, max_length=5000)
    bio: str | None = Field(default=None, max_length=5000)
    learning_goals: str | None = Field(default=None, max_length=5000)
    skills_discoverable: bool | None = None
    designation: str | None = Field(default=None, max_length=120)
    introduction: str | None = Field(default=None, max_length=5000)
    areas_of_expertise: str | None = Field(default=None, max_length=5000)
    research_interests: str | None = Field(default=None, max_length=5000)
    mentorship_interests: str | None = Field(default=None, max_length=5000)
    graduation_program: str | None = Field(default=None, max_length=120)
    professional_background: str | None = Field(default=None, max_length=5000)
    current_professional_field: str | None = Field(default=None, max_length=120)
    job_title: str | None = Field(default=None, max_length=120)
    company: str | None = Field(default=None, max_length=160)
    experience_years: int | None = Field(default=None, ge=0, le=80)
    linkedin_url: AnyHttpUrl | None = None
    github_url: AnyHttpUrl | None = None
    mentorship_available: bool | None = None

    @model_validator(mode="after")
    def graduation_after_start(self):
        if self.start_year is not None and self.graduation_year is not None and self.graduation_year < self.start_year:
            raise ValueError("Graduation year must be on or after start year.")
        return self


class ProfileRead(ProfileUpdate):
    model_config = ConfigDict(from_attributes=True, extra="ignore")
    id: UUID
    created_at: datetime
    updated_at: datetime
    profile_type: str
    user_id: UUID


class NamedItemsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    names: list[str] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_names(self):
        if any(not name.strip() or len(name.strip()) > 80 for name in self.names):
            raise ValueError("Names must contain 1 to 80 non-whitespace characters.")
        return self


class NamedItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str


ExperienceType = Literal["job", "internship", "research_fellowship", "teaching", "other"]
EmploymentType = Literal["full_time", "part_time", "contract", "internship", "volunteer", "other"]
SkillProficiency = Literal["beginner", "intermediate", "advanced", "expert"]


class ProfileExperienceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experience_type: ExperienceType
    organization: str = Field(min_length=1, max_length=160)
    position: str = Field(min_length=1, max_length=160)
    employment_type: EmploymentType
    start_date: date
    end_date: date | None = None
    description: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def validate_date_order(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("End date must be on or after start date.")
        return self


class ProfileExperienceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experience_type: ExperienceType | None = None
    organization: str | None = Field(default=None, min_length=1, max_length=160)
    position: str | None = Field(default=None, min_length=1, max_length=160)
    employment_type: EmploymentType | None = None
    start_date: date | None = None
    end_date: date | None = None
    description: str | None = Field(default=None, max_length=5000)


class ProfileExperienceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    profile_id: UUID
    experience_type: ExperienceType
    organization: str
    position: str
    employment_type: EmploymentType
    start_date: date
    end_date: date | None
    description: str | None
    created_at: datetime
    updated_at: datetime


class ProfilePublicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=240)
    research_project: str | None = Field(default=None, max_length=240)
    doi: str | None = Field(default=None, max_length=180)
    venue: str | None = Field(default=None, max_length=200)
    published_at: date | None = None
    url: AnyHttpUrl | None = None


class ProfilePublicationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=240)
    research_project: str | None = Field(default=None, max_length=240)
    doi: str | None = Field(default=None, max_length=180)
    venue: str | None = Field(default=None, max_length=200)
    published_at: date | None = None
    url: AnyHttpUrl | None = None


class ProfilePublicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    profile_id: UUID
    title: str
    research_project: str | None
    doi: str | None
    venue: str | None
    published_at: date | None
    url: str | None
    created_at: datetime
    updated_at: datetime


class ProfileSkillMetadataUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str | None = Field(default=None, max_length=80)
    proficiency: SkillProficiency


class ProfileSkillDetailRead(BaseModel):
    skill_id: UUID
    name: str
    category: str | None
    proficiency: SkillProficiency
    endorsement_count: int = Field(ge=0)


class ProfilePortfolioRecordCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record_type: Literal["ACHIEVEMENT", "CERTIFICATION"]
    title: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    issuing_organization: str | None = Field(default=None, max_length=160)
    credential_url: AnyHttpUrl | None = None
    occurred_at: date | None = None


class ProfilePortfolioRecordUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    issuing_organization: str | None = Field(default=None, max_length=160)
    credential_url: AnyHttpUrl | None = None
    occurred_at: date | None = None


class ProfilePortfolioRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    record_type: Literal["ACHIEVEMENT", "CERTIFICATION"]
    title: str
    description: str | None
    issuing_organization: str | None
    credential_url: str | None
    occurred_at: datetime | None


class PublicStudentProfileRead(BaseModel):
    user_id: UUID
    full_name: str
    headline: str | None = None
    university: str | None = None
    department: str | None = None
    location: str | None = None
    profile_picture_url: str | None = None
    cover_image_url: str | None = None
    bio: str | None = None
    career_goals: str | None = None
    degree: str | None = None
    major: str | None = None
    start_year: int | None = None
    graduation_year: int | None = None
    cgpa: float | None = None
    orcid_url: str | None = None
    google_scholar_url: str | None = None
    interests: list[str] = Field(default_factory=list)
    skills: list[ProfileSkillDetailRead] = Field(default_factory=list)
    experiences: list[ProfileExperienceRead] = Field(default_factory=list)
    publications: list[ProfilePublicationRead] = Field(default_factory=list)
    projects: list[ProjectRead] = Field(default_factory=list)
    records: list[ProfilePortfolioRecordRead] = Field(default_factory=list)
