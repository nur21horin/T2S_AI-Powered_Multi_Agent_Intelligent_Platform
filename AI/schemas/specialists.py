"""Structured inputs and outputs for platform-backed specialist agents."""
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from AI.schemas.base import BaseRequest


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CareerRequest(BaseRequest):
    career_goal: str = Field(min_length=1, max_length=160)
    max_opportunities: int = Field(default=5, ge=1, le=20)


class ResearchRequest(BaseRequest):
    area_of_interest: str | None = Field(default=None, max_length=200)
    max_opportunities: int = Field(default=5, ge=1, le=20)


class TeamMatchingRequest(BaseRequest):
    project_id: UUID | None = None
    project_context: str | None = Field(default=None, max_length=2000)
    required_skills: list[str] = Field(default_factory=list, max_length=20)
    max_candidates: int = Field(default=5, ge=1, le=20)
    research_team_search: bool = False

    @model_validator(mode="after")
    def require_matching_context(self):
        if not self.project_id and not (self.project_context or "").strip() and not self.required_skills:
            raise ValueError("Provide a project, context, or required skills.")
        if any(not skill.strip() or len(skill) > 80 for skill in self.required_skills):
            raise ValueError("Each required skill must be 1 to 80 characters.")
        return self


class RequiredSkills(StrictModel):
    required_skills: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(default_factory=list, max_length=20)


class KnowledgeRequest(BaseRequest):
    question: str = Field(min_length=1, max_length=2000)


class CareerOpportunity(StrictModel):
    opportunity_id: UUID
    relevance: float | None = Field(default=None, ge=0, le=1)
    rationale: str = Field(default="", max_length=500)


class CareerDraft(StrictModel):
    summary: str = Field(min_length=1, max_length=1500)
    skill_gaps: list[str] = Field(default_factory=list, max_length=20)
    roadmap: list[str] = Field(default_factory=list, max_length=12)
    opportunities: list[CareerOpportunity] = Field(default_factory=list, max_length=20)
    draft_content: str | None = Field(default=None, max_length=10000)


class CareerRecommendation(StrictModel):
    opportunity_id: UUID
    title: str
    organization: str
    application_url: str | None = None
    deadline: datetime | None = None
    relevance: float | None = None
    rationale: str


class CareerResponse(StrictModel):
    summary: str
    current_skills: list[str]
    skill_gaps: list[str]
    roadmap: list[str]
    opportunities: list[CareerRecommendation]
    data_limitations: list[str] = Field(default_factory=list)
    draft_content: str | None = None


class ResearchOpportunityDraft(StrictModel):
    opportunity_id: UUID
    rationale: str = Field(min_length=1, max_length=500)


class ResearchDraft(StrictModel):
    summary: str = Field(min_length=1, max_length=1500)
    project_ideas: list[str] = Field(default_factory=list, max_length=10)
    preparation: list[str] = Field(default_factory=list, max_length=12)
    opportunities: list[ResearchOpportunityDraft] = Field(default_factory=list, max_length=20)


class ResearchRecommendation(StrictModel):
    opportunity_id: UUID
    title: str
    organization: str
    description: str
    application_url: str | None = None
    deadline: datetime | None = None
    rationale: str


class ResearchResponse(StrictModel):
    summary: str
    current_interests: list[str]
    project_ideas: list[str]
    preparation: list[str]
    opportunities: list[ResearchRecommendation]
    data_limitations: list[str] = Field(default_factory=list)


class CandidateDraft(StrictModel):
    user_id: UUID
    compatibility: float = Field(ge=0, le=1)
    rationale: str = Field(min_length=1, max_length=500)


class TeamMatchingDraft(StrictModel):
    team_assessment: str = Field(min_length=1, max_length=1500)
    candidates: list[CandidateDraft] = Field(default_factory=list, max_length=20)


class TeammateRecommendation(StrictModel):
    user_id: UUID
    department: str | None = None
    matching_skills: list[str]
    compatibility: float
    rationale: str


class ResearchTeamRecommendation(StrictModel):
    team_id: UUID
    name: str
    description: str | None = None
    active_member_count: int
    research_project_titles: list[str]


class TeamMatchingResponse(StrictModel):
    team_assessment: str
    required_skills: list[str]
    candidates: list[TeammateRecommendation]
    research_teams: list[ResearchTeamRecommendation] = Field(default_factory=list)
    data_limitations: list[str] = Field(default_factory=list)


class KnowledgeSource(StrictModel):
    resource_id: UUID
    title: str
    url: str | None = None


class KnowledgeDraft(StrictModel):
    answer: str = Field(min_length=1, max_length=5000)
    source_ids: list[UUID] = Field(default_factory=list, max_length=20)


class KnowledgeResponse(StrictModel):
    answered: bool
    answer: str
    sources: list[KnowledgeSource] = Field(default_factory=list)
    limitation: str | None = None


class StudentSkillToolDetail(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    category: str | None = None
    proficiency: str = "beginner"
    endorsement_count: int = 0


class StudentSkillsToolData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    skills: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    skill_details: list[StudentSkillToolDetail] = Field(default_factory=list)


class OpportunityToolData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: UUID
    title: str
    description: str = ""
    organization: str
    application_url: str | None = None
    deadline: datetime | None = None
    matching_skills: list[str] = Field(default_factory=list)


class CandidateToolData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: UUID
    department: str | None = None
    skills: list[str] = Field(default_factory=list)
    matching_skills: list[str] = Field(default_factory=list)


class ResearchTeamToolData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: UUID
    name: str
    description: str | None = None
    active_member_count: int = Field(ge=0)
    research_project_titles: list[str] = Field(default_factory=list)


class ProjectToolData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    project_id: UUID
    title: str
    description: str | None = None
    objectives: str | None = None
    requirements: list[str] = Field(default_factory=list)


class ResourceToolData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: UUID
    title: str
    description: str | None = None
    url: str | None = None
