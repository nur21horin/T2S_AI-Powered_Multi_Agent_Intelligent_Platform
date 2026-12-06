from __future__ import annotations

import logging
import json
import urllib.error
import urllib.request
from datetime import UTC, datetime
from zoneinfo import ZoneInfo
from typing import Any, TypeVar
from uuid import UUID

from pydantic import BaseModel, ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import (
    OpportunityType,
    RoomVisibility,
    TaskStatus,
    TeamMembershipStatus,
    TeamStatus,
    TeamVisibility,
    UserRole,
)
from app.core.exceptions import AppException, ForbiddenError, NotFoundError
from app.models.opportunity import Opportunity
from app.models.project import Project
from app.models.profile import StudentProfile
from app.models.resource import Resource
from app.models.room import RoomMembership, TechnicalRoom
from app.models.skill import Interest, Skill, UserInterest, UserSkill
from app.models.task import Task
from app.models.student_reminder import StudentReminder
from app.models.submission import Submission
from app.models.team import Team, TeamMembership
from app.models.user import User
from app.schemas.ai_tools import (
    CandidateData,
    CandidateSearchInput,
    AssignedTaskInput,
    OpportunityData,
    OpportunityListInput,
    OpportunityQueryInput,
    PageInput,
    ProfileInput,
    ProjectInput,
    ProjectRequirementsData,
    ProgressData,
    ResearchTeamData,
    ResearchTeamSearchInput,
    ResearchQueryInput,
    ResourceQueryInput,
    ResourceData,
    ReminderCreateInput,
    StudentProfileData,
    StudentSkillsData,
    TaskData,
    TaskQueryInput,
    TaskSearchInput,
    ToolResult,
)
from app.services.opportunity_service import OpportunityService
from app.services.profile_service import ProfileService
from app.services.progress_service import ProgressService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.utils.pagination import Pagination

InputModel = TypeVar("InputModel", bound=BaseModel)
logger = logging.getLogger(__name__)


def _input(model: type[InputModel], value: InputModel | dict[str, Any] | None) -> InputModel:
    if value is None:
        return model()
    if isinstance(value, model):
        return value
    return model.model_validate(value)


def _page(value: PageInput) -> Pagination:
    return Pagination(page=value.page, limit=value.limit)


def _result(data: Any, explanation: str | None = None) -> dict[str, Any]:
    return ToolResult(data=data, explanation=explanation).model_dump(mode="json")


class AIToolsService:
    """Read-only, identity-scoped operations for application-controlled AI tools."""

    MAX_DISCOVERY_ROOMS = 20
    TOOL_INPUT_MODELS: dict[str, type[BaseModel]] = {
        "get_student_profile": ProfileInput,
        "get_student_skills": ProfileInput,
        "get_student_progress": ProfileInput,
        "get_available_tasks": TaskQueryInput,
        "get_assigned_tasks": AssignedTaskInput,
        "search_matching_tasks": TaskSearchInput,
        "search_student_profiles": CandidateSearchInput,
        "get_project_requirements": ProjectInput,
        "find_complementary_skills": CandidateSearchInput,
        "search_research_teams": ResearchTeamSearchInput,
        "get_available_opportunities": OpportunityListInput,
        "search_matching_opportunities": OpportunityQueryInput,
        "search_research_opportunities": ResearchQueryInput,
        "get_research_projects": PageInput,
        "retrieve_knowledge_resources": ResourceQueryInput,
        "semantic_search_resources": ResourceQueryInput,
        "search_learning_resources": ResourceQueryInput,
        "create_learning_reminder": ReminderCreateInput,
    }

    def __init__(self, db: Session, actor: User) -> None:
        self.db = db
        self.actor = actor

    def input_model_for(self, tool_name: str) -> type[BaseModel]:
        try:
            return self.TOOL_INPUT_MODELS[tool_name]
        except KeyError:
            raise ValueError("Unknown platform tool.") from None

    def execute_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Validate and execute a registered tool with an agent-safe error contract."""
        model = self.input_model_for(tool_name)
        try:
            validated = model.model_validate({} if arguments is None else arguments)
        except ValidationError:
            return ToolResult(success=False, error={
                "code": "invalid_arguments", "message": "Tool arguments are invalid."
            }).model_dump(mode="json")
        try:
            return getattr(self, tool_name)(validated)
        except ForbiddenError:
            return ToolResult(success=False, error={
                "code": "forbidden", "message": "You do not have permission to access this data."
            }).model_dump(mode="json")
        except NotFoundError:
            return ToolResult(success=False, error={
                "code": "not_found", "message": "The requested resource was not found."
            }).model_dump(mode="json")
        except AppException:
            return ToolResult(success=False, error={
                "code": "tool_error", "message": "The tool request could not be completed."
            }).model_dump(mode="json")
        except Exception:
            logger.exception("AI platform tool failed", extra={"tool_name": tool_name})
            return ToolResult(success=False, error={
                "code": "internal_error", "message": "The tool request could not be completed."
            }).model_dump(mode="json")

    def get_student_profile(self, arguments: ProfileInput | dict[str, Any] | None = None) -> dict[str, Any]:
        _input(ProfileInput, arguments)
        profile, kind = ProfileService(self.db).get(self.actor)
        # This is the caller's own profile. Do not include account/authentication fields.
        data = {column.name: getattr(profile, column.name) for column in profile.__table__.columns}
        data.pop("user_id", None)
        if kind == "student":
            data = {
                key: data.get(key)
                for key in (
                    "department", "headline", "university", "location", "degree", "major",
                    "start_year", "academic_year", "semester", "graduation_year", "bio",
                    "career_goals", "technical_background", "learning_goals",
                )
                if data.get(key) is not None
            }
        return _result(StudentProfileData(user_id=self.actor.id, role=self.actor.role.value,
                                          profile_type=kind, profile=data))

    def get_student_skills(self, arguments: ProfileInput | dict[str, Any] | None = None) -> dict[str, Any]:
        _input(ProfileInput, arguments)
        # Reuse service-level access semantics; querying relationship rows only reads caller data.
        skills = list(self.db.scalars(
            select(Skill.name).join(UserSkill).where(UserSkill.user_id == self.actor.id)
        ))
        interests = list(self.db.scalars(select(Interest.name).join(UserInterest).where(UserInterest.user_id == self.actor.id)))
        skill_rows = self.db.execute(
            select(Skill.name, UserSkill.category, UserSkill.proficiency, UserSkill.endorsement_count)
            .join(UserSkill, UserSkill.skill_id == Skill.id)
            .where(UserSkill.user_id == self.actor.id)
            .order_by(Skill.name)
        ).all()
        skill_details = [
            {
                "name": row.name,
                "category": row.category,
                "proficiency": row.proficiency,
                "endorsement_count": row.endorsement_count,
            }
            for row in skill_rows
        ]
        result = StudentSkillsData(
            skills=skills, interests=interests, skill_details=skill_details
        ).model_dump(exclude={"skill_details"} if not skill_details else set())
        return _result(result)

    def get_student_progress(self, arguments: ProfileInput | dict[str, Any] | None = None) -> dict[str, Any]:
        _input(ProfileInput, arguments)
        progress = ProgressService(self.db).personal(self.actor)
        return _result(ProgressData.model_validate(progress.model_dump()))

    def get_available_tasks(self, arguments: TaskQueryInput | dict[str, Any] | None = None) -> dict[str, Any]:
        params = _input(TaskQueryInput, arguments)
        rooms = self._visible_room_ids(params.room_id)
        records: list[Task] = []
        service = TaskService(self.db)
        for room_id in rooms:
            records.extend(service.list_for_room(self.actor, room_id, limit=100))
        records = [task for task in records if task.status == TaskStatus.PUBLISHED]
        return _result([self._task_data(task) for task in self._slice(records, params)])

    def get_assigned_tasks(self, arguments: AssignedTaskInput | dict[str, Any] | None = None) -> dict[str, Any]:
        params = _input(AssignedTaskInput, arguments)
        # The data model has room membership, not individual task assignment. Return tasks
        # available in the caller's active rooms, which is the platform's assignment scope.
        # Explicit room IDs are subject to the same active-membership check.
        room_ids = self._visible_room_ids(params.room_id, memberships_only=True)
        service = TaskService(self.db)
        records = [task for room_id in room_ids for task in service.list_for_room(self.actor, room_id, 100)
                   if task.status == TaskStatus.PUBLISHED]
        records = self._slice(records, params)
        submissions = {}
        if records:
            rows = self.db.execute(
                select(Submission.task_id, Submission.status)
                .where(Submission.user_id == self.actor.id, Submission.task_id.in_([task.id for task in records]))
                .order_by(Submission.submitted_at.desc())
            ).all()
            for task_id, status in rows:
                submissions.setdefault(task_id, status.value)
        return _result([self._task_data(task, submissions.get(task.id)) for task in records],
                       "Tasks are available through the student's active rooms; the platform has no separate assignment table. Submission status is shown where a submission exists.")

    def search_matching_tasks(self, arguments: TaskSearchInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(TaskSearchInput, arguments)
        result = self.get_available_tasks(params)
        records = [TaskData.model_validate(item) for item in result["data"]]
        terms = self._terms(params.query)
        matches = [task for task in records if self._matches(terms, task.title, task.description)]
        return _result(matches)

    def search_student_profiles(self, arguments: CandidateSearchInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(CandidateSearchInput, arguments)
        if self.actor.role != UserRole.STUDENT:
            raise ForbiddenError("Only students may search for student collaborators.")

        query = select(User.id, StudentProfile.department).join(
            StudentProfile, StudentProfile.user_id == User.id
        ).where(
            User.role == UserRole.STUDENT, User.is_active.is_(True), User.is_verified.is_(True),
            User.id != self.actor.id, StudentProfile.skills_discoverable.is_(True),
        )
        requested = {" ".join(skill.casefold().split()) for skill in params.skills}
        text_terms = self._terms(params.query or "")
        if requested:
            matching_ids = select(UserSkill.user_id).join(Skill).where(
                Skill.normalized_name.in_(requested)
            )
            query = query.where(User.id.in_(matching_ids))
        for term in text_terms:
            pattern = f"%{self._escape_like(term)}%"
            skill_match = select(UserSkill.user_id).join(Skill).where(
                UserSkill.user_id == User.id, Skill.name.ilike(pattern, escape="\\")
            ).exists()
            query = query.where(or_(StudentProfile.department.ilike(pattern, escape="\\"), skill_match))

        page_rows = self.db.execute(
            query.order_by(User.created_at, User.id)
            .offset((params.page - 1) * params.limit)
            .limit(params.limit)
        ).all()
        if not page_rows:
            return _result([])

        candidate_ids = [user_id for user_id, _ in page_rows]
        skill_rows = self.db.execute(
            select(UserSkill.user_id, Skill.name)
            .join(Skill, Skill.id == UserSkill.skill_id)
            .where(UserSkill.user_id.in_(candidate_ids))
        ).all()
        skills_by_user: dict[UUID, list[str]] = {user_id: [] for user_id in candidate_ids}
        for user_id, skill_name in skill_rows:
            normalized = skill_name.strip().casefold()
            if requested and normalized not in requested:
                continue
            if text_terms and not requested and not any(term in normalized for term in text_terms):
                continue
            skills_by_user[user_id].append(skill_name)

        results = [
            CandidateData(user_id=user_id, department=department,
                          skills=skills_by_user[user_id], matching_skills=skills_by_user[user_id])
            for user_id, department in page_rows
        ]
        return _result(results)

    def get_project_requirements(self, arguments: ProjectInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(ProjectInput, arguments)
        project = ProjectService(self.db).get(self.actor, params.project_id)
        return _result(ProjectRequirementsData(
            project_id=project["id"], title=project["title"], description=project.get("description"),
            objectives=project.get("objectives"), project_type=project.get("project_type"),
            requirements=self._requirements(project.get("objectives")),
        ))

    def find_complementary_skills(self, arguments: CandidateSearchInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(CandidateSearchInput, arguments)
        return self.search_student_profiles(params)

    def search_research_teams(
        self, arguments: ResearchTeamSearchInput | dict[str, Any] | None = None
    ) -> dict[str, Any]:
        params = _input(ResearchTeamSearchInput, arguments)
        research_projects = select(Project.id).where(
            Project.team_id == Team.id,
            Project.project_type.ilike("%research%"),
        )
        query = select(Team).join(User, User.id == Team.owner_id).where(
            Team.visibility == TeamVisibility.PUBLIC,
            Team.status == TeamStatus.ACTIVE,
            User.is_active.is_(True),
            User.is_verified.is_(True),
            research_projects.exists(),
        )
        stop_words = {
            "find", "me", "a", "an", "the", "research", "team", "teams", "group",
            "groups", "lab", "labs", "for", "of", "with", "join", "discover",
            "recommend", "can", "you", "please", "looking", "is", "there",
        }
        terms = [
            term for term in self._terms(params.query or "")
            if term not in stop_words
        ]
        search_terms = list(dict.fromkeys([*terms, *(skill.casefold() for skill in params.skills)]))
        if search_terms:
            matches = []
            for term in search_terms:
                pattern = f"%{self._escape_like(term)}%"
                project_match = select(Project.id).where(
                    Project.team_id == Team.id,
                    Project.project_type.ilike("%research%"),
                    or_(
                        Project.title.ilike(pattern, escape="\\"),
                        Project.description.ilike(pattern, escape="\\"),
                        Project.objectives.ilike(pattern, escape="\\"),
                    ),
                ).exists()
                matches.extend((
                    Team.name.ilike(pattern, escape="\\"),
                    Team.description.ilike(pattern, escape="\\"),
                    project_match,
                ))
            query = query.where(or_(*matches))
        teams = list(
            self.db.scalars(
                query.order_by(Team.name, Team.id)
                .offset((params.page - 1) * params.limit)
                .limit(params.limit)
            )
        )
        if not teams:
            return _result([], "No matching active public research teams are currently available.")
        team_ids = [team.id for team in teams]
        member_counts = dict(self.db.execute(
            select(TeamMembership.team_id, func.count(TeamMembership.user_id))
            .where(
                TeamMembership.team_id.in_(team_ids),
                TeamMembership.status == TeamMembershipStatus.ACTIVE,
            )
            .group_by(TeamMembership.team_id)
        ).all())
        project_rows = self.db.execute(
            select(Project.team_id, Project.title)
            .where(
                Project.team_id.in_(team_ids),
                Project.project_type.ilike("%research%"),
            )
            .order_by(Project.title)
        ).all()
        titles_by_team: dict[UUID, list[str]] = {team_id: [] for team_id in team_ids}
        for team_id, title in project_rows:
            titles_by_team[team_id].append(title)
        return _result([
            ResearchTeamData(
                id=team.id,
                name=team.name,
                description=team.description,
                active_member_count=member_counts.get(team.id, 0),
                research_project_titles=titles_by_team[team.id],
            )
            for team in teams
        ])

    def get_available_opportunities(self, arguments: OpportunityListInput | dict[str, Any] | None = None) -> dict[str, Any]:
        params = _input(OpportunityListInput, arguments)
        records = OpportunityService(self.db).list_public(self.actor, _page(params), params.opportunity_type)
        return _result([self._opportunity_data(item) for item in records])

    def search_matching_opportunities(self, arguments: OpportunityQueryInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(OpportunityQueryInput, arguments)
        page = PageInput(page=1, limit=100)
        records = OpportunityService(self.db).list_public(self.actor, _page(page), params.opportunity_type)
        terms = self._terms(params.query or "")
        requested = [skill.strip() for skill in params.skills if skill.strip()]
        output = []
        for item in records:
            text = (item.title, item.description, item.organization)
            matched = [skill for skill in requested if self._matches(self._terms(skill), *text)]
            if requested and not matched:
                continue
            if terms and not self._matches(terms, *text):
                continue
            output.append(self._opportunity_data(item))
        explanation = (
            "Results were text-filtered, but records do not contain structured skill requirements; verified skill matches are unavailable."
            if requested else None
        )
        return _result(output[(params.page - 1) * params.limit:params.page * params.limit], explanation)

    def search_research_opportunities(self, arguments: ResearchQueryInput | dict[str, Any] | None = None) -> dict[str, Any]:
        params = _input(ResearchQueryInput, arguments)
        records = OpportunityService(self.db).list_public(self.actor, _page(params), OpportunityType.RESEARCH)
        terms = self._terms(params.query or "")
        results = [self._opportunity_data(item) for item in records
                   if not terms or self._matches(terms, item.title, item.description, item.organization)]
        return _result(results, None if results else "No published research opportunities are currently available.")

    def get_research_projects(self, arguments: PageInput | dict[str, Any] | None = None) -> dict[str, Any]:
        params = _input(PageInput, arguments)
        records = OpportunityService(self.db).list_public(self.actor, _page(params), OpportunityType.RESEARCH)
        results = [self._opportunity_data(item) for item in records]
        return _result(results, None if results else "No published research projects are currently available.")

    def retrieve_knowledge_resources(self, arguments: ResourceQueryInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(ResourceQueryInput, arguments)
        terms = self._terms(params.query)
        query = (
            select(Resource)
            .outerjoin(Resource.skills)
            .options(selectinload(Resource.skills))
            .distinct()
        )
        if terms:
            query = query.where(or_(*[
                or_(
                    Resource.title.ilike(f"%{self._escape_like(term)}%", escape="\\"),
                    Resource.description.ilike(f"%{self._escape_like(term)}%", escape="\\"),
                    Skill.name.ilike(f"%{self._escape_like(term)}%", escape="\\"),
                )
                for term in terms
            ]))
        records = self.db.scalars(
            query.order_by(Resource.title, Resource.id)
            .offset((params.page - 1) * params.limit)
            .limit(params.limit)
        )
        data = [
            ResourceData(
                id=item.id,
                title=item.title,
                description=item.description,
                url=item.url,
                difficulty=item.difficulty,
                skills=[skill.name for skill in item.skills],
            )
            for item in records
        ]
        return _result(data)

    def semantic_search_resources(self, arguments: ResourceQueryInput | dict[str, Any]) -> dict[str, Any]:
        _input(ResourceQueryInput, arguments)
        return _result(
            [],
            "Semantic search is unavailable because no embeddings or vector index are configured; use keyword-based resource retrieval.",
        )

    def search_learning_resources(self, arguments: ResourceQueryInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(ResourceQueryInput, arguments)
        from app.core.config import get_settings

        configured_key = get_settings().tavily_api_key
        if configured_key is None or not configured_key.get_secret_value().strip():
            return _result([], "External learning-resource search is unavailable because TAVILY_API_KEY is not configured.")
        body = json.dumps({
            "api_key": configured_key.get_secret_value(),
            "query": params.query,
            "search_depth": "basic",
            "max_results": min(params.limit, 8),
            "include_answer": False,
        }).encode("utf-8")
        request = urllib.request.Request(
            "https://api.tavily.com/search", data=body,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                payload = json.loads(response.read(1_000_000).decode("utf-8"))
            results = payload.get("results", []) if isinstance(payload, dict) else []
            verified = [
                {"title": row["title"], "url": row["url"], "description": row.get("content", "")[:1200],
                 "cost_status": "not_verified", "published_date": row.get("published_date")}
                for row in results if isinstance(row, dict) and isinstance(row.get("title"), str)
                and isinstance(row.get("url"), str) and row["url"].startswith(("https://", "http://"))
            ][:params.limit]
            return _result(verified, "Search results are live source links. Price, enrollment, and course availability were not verified by this search.")
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            logger.info("Learning-resource search unavailable", extra={"provider": "tavily"})
            return _result([], "External learning-resource search is temporarily unavailable; no resources are being claimed.")

    def create_learning_reminder(self, arguments: ReminderCreateInput | dict[str, Any]) -> dict[str, Any]:
        params = _input(ReminderCreateInput, arguments)
        if self.actor.role != UserRole.STUDENT:
            raise ForbiddenError("Learning reminders are available to students only.")
        now = datetime.now(UTC)
        remind_at = params.remind_at.astimezone(UTC)
        if remind_at <= now:
            return ToolResult(success=False, error={
                "code": "invalid_reminder_time", "message": "Reminder time must be in the future."
            }).model_dump(mode="json")
        if params.remind_at.utcoffset() != remind_at.astimezone(ZoneInfo(params.timezone)).utcoffset():
            return ToolResult(success=False, error={
                "code": "timezone_mismatch",
                "message": "The provided UTC offset does not match the selected timezone at that date and time.",
            }).model_dump(mode="json")
        if params.task_id is not None:
            task = TaskService(self.db).get(self.actor, params.task_id)
            if task.status != TaskStatus.PUBLISHED:
                raise NotFoundError("Task not found.")
        reminder = StudentReminder(
            user_id=self.actor.id, task_id=params.task_id, title=params.title,
            remind_at=remind_at, timezone=params.timezone, status="PENDING",
        )
        self.db.add(reminder)
        self.db.commit()
        self.db.refresh(reminder)
        return _result({
            "id": reminder.id, "title": reminder.title, "remind_at": reminder.remind_at,
            "timezone": reminder.timezone, "status": reminder.status,
        }, "Reminder saved. It will appear as an in-app notification when due.")

    def _visible_room_ids(self, room_id: UUID | None, memberships_only: bool = False) -> list[UUID]:
        if room_id is not None:
            if memberships_only:
                membership = self.db.scalar(select(RoomMembership.id).where(
                    RoomMembership.room_id == room_id,
                    RoomMembership.user_id == self.actor.id,
                    RoomMembership.is_active.is_(True),
                ))
                if membership is None:
                    # Match the existing not-found behavior for inaccessible private rooms.
                    raise NotFoundError("Room not found.")
            return [room_id]
        query = select(TechnicalRoom.id).where(TechnicalRoom.is_archived.is_(False))
        if memberships_only:
            query = query.join(RoomMembership, RoomMembership.room_id == TechnicalRoom.id).where(
                RoomMembership.user_id == self.actor.id, RoomMembership.is_active.is_(True))
        else:
            membership = select(RoomMembership.id).where(RoomMembership.room_id == TechnicalRoom.id,
                RoomMembership.user_id == self.actor.id, RoomMembership.is_active.is_(True)).exists()
            query = query.where(or_(TechnicalRoom.visibility == RoomVisibility.PUBLIC, membership))
        return list(self.db.scalars(query.distinct().order_by(TechnicalRoom.id).limit(self.MAX_DISCOVERY_ROOMS)))

    @staticmethod
    def _task_data(task: Task, submission_status: str | None = None) -> TaskData:
        return TaskData(id=task.id, room_id=task.room_id, title=task.title, description=task.description,
                        difficulty=task.difficulty, status=task.status, starts_at=task.starts_at, due_at=task.due_at,
                        submission_status=submission_status)

    @staticmethod
    def _opportunity_data(item: Opportunity, skills: list[str] | None = None) -> OpportunityData:
        return OpportunityData(id=item.id, title=item.title, description=item.description,
            opportunity_type=item.opportunity_type, organization=item.organization, location=item.location,
            application_url=item.application_url, deadline=item.deadline, matching_skills=skills or [])

    @staticmethod
    def _slice(records: list[Any], params: PageInput) -> list[Any]:
        return records[(params.page - 1) * params.limit:params.page * params.limit]

    @staticmethod
    def _terms(value: str) -> list[str]:
        return [term.casefold() for term in value.split() if term.strip()]

    @staticmethod
    def _escape_like(value: str) -> str:
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    @classmethod
    def _matches(cls, terms: list[str], *values: str | None) -> bool:
        haystack = " ".join(value or "" for value in values).casefold()
        return all(term in haystack for term in terms)

    @staticmethod
    def _requirements(objectives: str | None) -> list[str]:
        if not objectives:
            return []
        return [line.strip(" -\t") for line in objectives.splitlines() if line.strip(" -\t")]


# Name retained for concise imports from endpoint wiring.
AIToolService = AIToolsService
