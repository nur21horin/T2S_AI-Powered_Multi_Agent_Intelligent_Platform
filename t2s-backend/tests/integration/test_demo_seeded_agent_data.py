from __future__ import annotations

import sys
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import URL, func, select, text
from sqlalchemy.orm import Session

BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = BACKEND_ROOT.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from AI.agents.career_agent import CareerAgent
from AI.agents.knowledge_agent import KnowledgeAgent
from AI.agents.orchestrator import Orchestrator
from AI.agents.profile_skill_agent import ProfileSkillAgent
from AI.agents.task_agent import TaskAgent
from AI.agents.team_matcing_agent import TeamMatchingAgent
from AI.exceptions import AgentError
from AI.schemas.specialists import CareerRequest, KnowledgeRequest, TeamMatchingRequest
from AI.schemas.orchestrator import OrchestratorRequest
from AI.schemas.task import TaskProgressInput
from AI.tools.platform import PlatformToolExecutor
from app.core.config import Settings
from app.core.enums import UserRole
from app.db.session import create_db_engine
from app.main import create_app
from app.models import (
    AlumniProfile,
    CareerGuidance,
    Hackathon,
    Interest,
    Notification,
    MentorshipRequest,
    Opportunity,
    Project,
    Resource,
    Skill,
    StudentProfile,
    StudentPortfolioRecord,
    StudentReminder,
    Task,
    TeacherProfile,
    Team,
    User,
)
from app.scripts.seed_demo_data import PASSWORDS, seed_demo_data
from app.security.passwords import verify_password
from app.security.tokens import create_access_token
from app.services.ai_tools_service import AIToolsService


@pytest.fixture(scope="module")
def seeded_demo_database(tmp_path_factory):
    database_file = tmp_path_factory.mktemp("demo-database") / "seed.sqlite3"
    database_url = URL.create("sqlite", database=str(database_file)).render_as_string(
        hide_password=False
    )
    settings = Settings.model_validate({
        "app_env": "development",
        "database_url": SecretStr(database_url),
    })
    first_run = seed_demo_data(settings)
    engine = create_db_engine(settings)
    try:
        with Session(engine) as db, db.begin():
            db.add(User(
                email="existing.member@example.com",
                full_name="Existing Member",
                password_hash="pre-existing-password-hash",
                role=UserRole.STUDENT,
                is_active=False,
                is_verified=False,
            ))
    finally:
        engine.dispose()
    second_run = seed_demo_data(settings)
    return settings, first_run, second_run


class FailingRecordingProvider:
    """Capture grounded prompt data while ensuring tests never fabricate AI output."""

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def invoke_text(self, messages: list[Any]) -> str:
        self.prompts.append("\n".join(str(message.content) for message in messages))
        raise RuntimeError("No live model is configured for this integration test.")


def _row_count(db: Session, model: type[Any]) -> int:
    count = db.scalar(select(func.count()).select_from(model))
    assert count is not None
    return count


def test_seed_counts_credentials_and_idempotence(seeded_demo_database):
    settings, first_run, second_run = seeded_demo_database
    assert first_run["users"] == 108
    assert first_run["student_profiles"] == 100
    assert first_run["teacher_profiles"] == 3
    assert first_run["alumni_profiles"] == 5
    assert first_run["skills"] == 41
    assert first_run["learning_resources"] == 30
    assert first_run["opportunities"] == 20
    assert first_run["projects"] == 115
    assert first_run["tasks"] == 30
    assert first_run["teams"] == 5
    assert first_run["hackathons"] == 5
    assert first_run["notifications"] == 100
    assert first_run["student_reminders"] == 100
    assert first_run["student_achievements"] == 200
    assert first_run["student_courses"] == 300
    assert first_run["student_activities"] == 300
    assert first_run["career_guidance"] == 4
    assert first_run["mentorship_requests"] == 10
    assert sum(second_run.values()) == 0

    engine = create_db_engine(settings)
    try:
        with Session(engine) as db:
            assert _row_count(db, User) == 109
            preserved = db.scalar(select(User).where(User.email == "existing.member@example.com"))
            assert preserved is not None
            assert preserved.full_name == "Existing Member"
            assert not preserved.is_active and not preserved.is_verified
            assert _row_count(db, StudentProfile) == 100
            assert _row_count(db, TeacherProfile) == 3
            assert _row_count(db, AlumniProfile) == 5
            assert _row_count(db, Skill) == 41
            assert _row_count(db, Interest) >= 6
            assert _row_count(db, Resource) == 30
            assert _row_count(db, Opportunity) == 20
            assert _row_count(db, Project) == 115
            assert _row_count(db, Task) == 30
            assert _row_count(db, Team) == 5
            assert _row_count(db, Hackathon) == 5
            assert _row_count(db, Notification) == 100
            assert _row_count(db, StudentReminder) == 100
            assert _row_count(db, StudentPortfolioRecord) == 800
            assert _row_count(db, CareerGuidance) == 4
            assert _row_count(db, MentorshipRequest) == 10
            assert db.execute(text("PRAGMA foreign_key_check")).all() == []
            for role in (UserRole.STUDENT, UserRole.TEACHER, UserRole.ALUMNI):
                account = db.scalar(select(User).where(User.email == f"{role.value.lower()}.demo@example.com"))
                assert account is not None
                assert account.role == role
                assert account.is_active and account.is_verified
                assert verify_password(PASSWORDS[role], account.password_hash)
            visible_students = db.scalars(
                select(StudentProfile).where(StudentProfile.leaderboard_visible.is_(True))
            ).all()
            assert len(visible_students) == 100
            assert all(profile.cgpa is not None and profile.graduation_year is not None for profile in visible_students)
    finally:
        engine.dispose()


def test_all_specialist_agents_read_actual_seeded_platform_records(seeded_demo_database):
    settings, _, _ = seeded_demo_database
    engine = create_db_engine(settings)
    try:
        with Session(engine) as db:
            student = db.scalar(select(User).where(User.email == "student.demo@example.com"))
            assert student is not None
            tools = PlatformToolExecutor(AIToolsService(db, student))
            resource_data = tools.execute(
                "retrieve_knowledge_resources",
                {"query": "Python", "page": 1, "limit": 100},
            )["data"]
            python_resource = next(
                item for item in resource_data if item["title"] == "Python Tutorial"
            )
            assert "Python" in python_resource["skills"]
            assert python_resource["difficulty"] == "BEGINNER"

            career_provider = FailingRecordingProvider()
            with pytest.raises(AgentError):
                CareerAgent(tools, llm_provider=career_provider).recommend(
                    CareerRequest(career_goal="Transition from data analysis to machine learning")
                )
            assert "[DEMO] ML Research Internship" in career_provider.prompts[0]
            assert "technical_background" in career_provider.prompts[0]
            assert "Computer Science" in career_provider.prompts[0]
            assert str(student.id) not in career_provider.prompts[0]

            profile_provider = FailingRecordingProvider()
            with pytest.raises(AgentError):
                ProfileSkillAgent(
                    platform_tools=tools, llm_provider=profile_provider
                ).analyze_profile("I want to strengthen my data skills.")
            assert "Computer Science" in profile_provider.prompts[0]
            assert "Pandas" in profile_provider.prompts[0]
            assert str(student.id) not in profile_provider.prompts[0]

            task_provider = FailingRecordingProvider()
            task_agent = TaskAgent(platform_tools=tools, llm_provider=task_provider)
            task_context = task_agent._platform_study_context("Study data science.")
            assert "[DEMO] Profile a public dataset" in task_context
            other_student = db.scalar(
                select(User).where(User.email == "student.02.demo@example.com")
            )
            assert other_student is not None
            with pytest.raises(AgentError):
                task_agent._track_progress(
                    TaskProgressInput(student_id=str(other_student.id))
                )
            assert task_provider.prompts == []
            with pytest.raises(AgentError):
                task_agent._track_progress(TaskProgressInput(student_id=str(student.id)))
            assert "[DEMO] Profile a public dataset" in task_provider.prompts[0]
            assert "progress_summary" in task_provider.prompts[0]
            assert str(student.id) not in task_provider.prompts[0]

            knowledge_provider = FailingRecordingProvider()
            with pytest.raises(AgentError):
                KnowledgeAgent(tools, llm_provider=knowledge_provider).answer(
                    KnowledgeRequest(question="Find an official Python tutorial")
                )
            assert "Python Tutorial" in knowledge_provider.prompts[0]
            assert "https://docs.python.org/3/tutorial/" in knowledge_provider.prompts[0]

            matching_provider = FailingRecordingProvider()
            with pytest.raises(AgentError):
                TeamMatchingAgent(tools, llm_provider=matching_provider).match(
                    TeamMatchingRequest(required_skills=["Figma"])
                )
            figma_student = db.scalar(
                select(User).where(User.email == "student.05.demo@example.com")
            )
            assert figma_student is not None
            assert "Mina Patel" not in matching_provider.prompts[0]
            assert str(figma_student.id) in matching_provider.prompts[0]
            assert "Figma" in matching_provider.prompts[0]
            assert "matching_skills" in matching_provider.prompts[0]

            research_teams = tools.execute(
                "search_research_teams",
                {"query": "Find a research team", "page": 1, "limit": 20},
            )
            assert research_teams["success"] is True
            assert research_teams["data"]
            actual_research_teams = {
                team.name
                for team in db.scalars(
                    select(Team)
                    .join(Project, Project.team_id == Team.id)
                    .where(Project.project_type == "Research")
                ).all()
            }
            assert {item["name"] for item in research_teams["data"]} <= actual_research_teams
            team_response = TeamMatchingAgent(tools, llm_provider=FailingRecordingProvider()).match(
                TeamMatchingRequest(
                    project_context="Research team",
                    research_team_search=True,
                    context={"query": "Find a research team"},
                )
            )
            assert team_response.research_teams
            assert all(item.name in actual_research_teams for item in team_response.research_teams)
            assert team_response.candidates == []

            routed_response = Orchestrator(
                platform_tools=tools,
                llm_provider=FailingRecordingProvider(),
            ).run(OrchestratorRequest(query="Find a research team"))
            assert routed_response.success is True
            assert routed_response.routed_agents == ["TeamMatchingAgent"]
            assert routed_response.outcomes[0].success is True
            assert "Active public research teams returned by the platform database" in routed_response.response
            assert all(name in routed_response.response for name in actual_research_teams)
    finally:
        engine.dispose()


def test_seeded_leaderboard_api_and_student_skill_api(seeded_demo_database):
    settings, _, _ = seeded_demo_database
    settings = settings.model_copy(
        update={"trusted_hosts": ["testserver", "localhost", "127.0.0.1"]}
    )
    engine = create_db_engine(settings)
    app = create_app(settings)

    class NonRevokedTokenStore:
        def exists(self, name: str) -> int:
            return 0

    app.state.redis_client = NonRevokedTokenStore()
    try:
        with Session(engine) as db:
            alumni = db.scalar(select(User).where(User.email == "alumni.demo@example.com"))
            student = db.scalar(select(User).where(User.email == "student.demo@example.com"))
            assert alumni is not None and student is not None
            alumni_headers = {
                "Authorization": f"Bearer {create_access_token(alumni.id, settings, alumni.auth_version)}"
            }
            student_headers = {
                "Authorization": f"Bearer {create_access_token(student.id, settings, student.auth_version)}"
            }

        with TestClient(app) as client:
            leaderboard = client.get(
                "/api/v1/leaderboard?ranking=academic&page=1&limit=10",
                headers=alumni_headers,
            )
            assert leaderboard.status_code == 200, leaderboard.text
            payload = leaderboard.json()
            assert payload["total"] == 100
            assert len(payload["entries"]) == 10
            assert len(payload["top_three"]) == 3
            assert payload["entries"][0]["rank"] >= 1

            filtered = client.get(
                "/api/v1/leaderboard?ranking=skills&skill=Python&department=Computer&page=1&limit=100",
                headers=alumni_headers,
            )
            assert filtered.status_code == 200, filtered.text
            assert filtered.json()["total"] > 0
            assert all(
                "Python" in entry["skills"] and "Computer" in entry["department"]
                for entry in filtered.json()["entries"]
            )

            profile_response = client.get(
                f"/api/v1/leaderboard/students/{payload['entries'][0]['user_id']}",
                headers=alumni_headers,
            )
            assert profile_response.status_code == 200, profile_response.text
            student_profile = profile_response.json()
            assert student_profile["academic_rank"] is not None
            assert student_profile["skill_activity_rank"] is not None
            assert student_profile["projects"]
            assert student_profile["achievements"]
            assert student_profile["courses"]
            assert student_profile["activities"]

            skills = client.get("/api/v1/profiles/me/skills", headers=student_headers)
            assert skills.status_code == 200, skills.text
            assert "Pandas" in {item["name"] for item in skills.json()}
            assert client.get(
                "/api/v1/leaderboard", headers=student_headers
            ).status_code == 403

            hidden_student_id = UUID(payload["entries"][-1]["user_id"])
            with Session(engine) as db:
                hidden_student = db.get(User, hidden_student_id)
                hidden_profile = db.scalar(
                    select(StudentProfile).where(
                        StudentProfile.user_id == hidden_student_id
                    )
                )
                assert hidden_student is not None and hidden_profile is not None
                hidden_profile.leaderboard_visible = False
                hidden_student_headers = {
                    "Authorization": (
                        f"Bearer {create_access_token(hidden_student.id, settings, hidden_student.auth_version)}"
                    )
                }
                db.commit()

            hidden_listing = client.get(
                "/api/v1/leaderboard?ranking=academic&page=1&limit=100",
                headers=alumni_headers,
            )
            assert hidden_listing.status_code == 200
            assert hidden_listing.json()["total"] == 99
            hidden_profile_url = f"/api/v1/leaderboard/students/{hidden_student_id}"
            assert client.get(hidden_profile_url, headers=alumni_headers).status_code == 404
            owner_profile = client.get(
                hidden_profile_url, headers=hidden_student_headers
            )
            assert owner_profile.status_code == 200, owner_profile.text
            assert owner_profile.json()["academic_rank"] is None
    finally:
        engine.dispose()


def test_alumni_workspace_persists_opportunities_guidance_and_mentorship(seeded_demo_database):
    settings, _, _ = seeded_demo_database
    settings = settings.model_copy(
        update={"trusted_hosts": ["testserver", "localhost", "127.0.0.1"]}
    )
    engine = create_db_engine(settings)
    app = create_app(settings)

    class NonRevokedTokenStore:
        def exists(self, name: str) -> int:
            return 0

    app.state.redis_client = NonRevokedTokenStore()
    try:
        with Session(engine) as db:
            alumni = db.scalar(select(User).where(User.email == "alumni.demo@example.com"))
            student = db.scalar(select(User).where(User.email == "student.06.demo@example.com"))
            assert alumni is not None and student is not None
            alumni_headers = {
                "Authorization": f"Bearer {create_access_token(alumni.id, settings, alumni.auth_version)}"
            }
            student_headers = {
                "Authorization": f"Bearer {create_access_token(student.id, settings, student.auth_version)}"
            }

        with TestClient(app) as client:
            opportunity = client.post(
                "/api/v1/opportunities",
                headers=alumni_headers,
                json={
                    "title": "[DEMO] Workspace API internship",
                    "description": "Synthetic workflow test listing; not a real opening.",
                    "opportunity_type": "INTERNSHIP",
                    "organization": "T2S Demo",
                },
            )
            assert opportunity.status_code == 201, opportunity.text
            opportunity_id = opportunity.json()["id"]
            published = client.post(
                f"/api/v1/opportunities/{opportunity_id}/publish",
                headers=alumni_headers,
            )
            assert published.status_code == 200, published.text
            student_listings = client.get(
                "/api/v1/opportunities", headers=student_headers
            )
            assert opportunity_id in {item["id"] for item in student_listings.json()}

            guidance = client.post(
                "/api/v1/alumni/guidance",
                headers=alumni_headers,
                json={
                    "title": "[DEMO] CV workflow test",
                    "content": "Synthetic advice for testing published guidance.",
                    "topic": "CV_GUIDANCE",
                },
            )
            assert guidance.status_code == 201, guidance.text
            guidance_id = guidance.json()["id"]
            assert guidance.json()["status"] == "DRAFT"
            assert client.post(
                f"/api/v1/alumni/guidance/{guidance_id}/publish",
                headers=alumni_headers,
            ).status_code == 200
            student_guidance = client.get(
                "/api/v1/alumni/guidance", headers=student_headers
            )
            assert guidance_id in {item["id"] for item in student_guidance.json()}

            request = client.post(
                "/api/v1/alumni/mentorship-requests",
                headers=student_headers,
                json={
                    "alumni_id": str(alumni.id),
                    "message": "[DEMO] Request for API workflow verification.",
                },
            )
            assert request.status_code == 201, request.text
            request_id = request.json()["id"]
            assert request.json()["status"] == "PENDING"
            assert client.post(
                f"/api/v1/alumni/mentorship-requests/{request_id}/accept",
                headers=student_headers,
            ).status_code == 403
            accepted = client.post(
                f"/api/v1/alumni/mentorship-requests/{request_id}/accept",
                headers=alumni_headers,
            )
            assert accepted.status_code == 200, accepted.text
            assert accepted.json()["status"] == "ACCEPTED"

            dashboard = client.get("/api/v1/alumni/dashboard", headers=alumni_headers)
            assert dashboard.status_code == 200, dashboard.text
            assert dashboard.json()["active_opportunities"] >= 1
            assert dashboard.json()["published_guidance"] >= 1
    finally:
        engine.dispose()


def test_student_mentorship_request_lifecycle_and_permissions(seeded_demo_database):
    settings, _, _ = seeded_demo_database
    settings = settings.model_copy(
        update={"trusted_hosts": ["testserver", "localhost", "127.0.0.1"]}
    )
    engine = create_db_engine(settings)
    app = create_app(settings)

    class NonRevokedTokenStore:
        def exists(self, name: str) -> int:
            return 0

    app.state.redis_client = NonRevokedTokenStore()
    try:
        with Session(engine) as db:
            alumni = db.scalar(select(User).where(User.email == "alumni.demo@example.com"))
            other_alumni = db.scalar(select(User).where(User.email == "alumni.02.demo@example.com"))
            accepting_student = db.scalar(select(User).where(User.email == "student.11.demo@example.com"))
            rejecting_student = db.scalar(select(User).where(User.email == "student.12.demo@example.com"))
            cancelling_student = db.scalar(select(User).where(User.email == "student.13.demo@example.com"))
            assert all(
                (alumni, other_alumni, accepting_student, rejecting_student, cancelling_student)
            )

            alumni_id = alumni.id
            accepting_student_id = accepting_student.id
            def headers(user: User) -> dict[str, str]:
                return {
                    "Authorization": (
                        f"Bearer {create_access_token(user.id, settings, user.auth_version)}"
                    )
                }

            alumni_headers = headers(alumni)
            other_alumni_headers = headers(other_alumni)
            accepting_headers = headers(accepting_student)
            rejecting_headers = headers(rejecting_student)
            cancelling_headers = headers(cancelling_student)

        with TestClient(app) as client:
            added_skills = client.put(
                "/api/v1/profiles/me/skills",
                headers=alumni_headers,
                json={"names": ["Mentorship Workflow Testing"]},
            )
            assert added_skills.status_code == 200, added_skills.text

            directory = client.get("/api/v1/alumni/mentors?limit=100", headers=accepting_headers)
            assert directory.status_code == 200, directory.text
            listed_mentor = next(
                item for item in directory.json() if item["user_id"] == str(alumni_id)
            )
            assert listed_mentor["department"] == "Computer Science"
            assert listed_mentor["company"] == "T2S Demo Alumni Network"
            assert listed_mentor["job_title"] == "Senior Software Engineer"
            assert "Mentorship Workflow Testing" in listed_mentor["skills"]
            detail = client.get(
                f"/api/v1/alumni/mentors/{alumni_id}", headers=accepting_headers
            )
            assert detail.status_code == 200, detail.text
            assert detail.json()["user_id"] == str(alumni_id)

            first_request = client.post(
                "/api/v1/alumni/mentorship-requests",
                headers=accepting_headers,
                json={
                    "alumni_id": str(alumni_id),
                    "message": "I want guidance transitioning from coursework to software engineering.",
                },
            )
            assert first_request.status_code == 201, first_request.text
            first_id = first_request.json()["id"]
            assert first_request.json()["student_id"] == str(accepting_student_id)
            assert first_request.json()["alumni_id"] == str(alumni_id)

            alumni_requests = client.get(
                "/api/v1/alumni/mentorship-requests?limit=100",
                headers=alumni_headers,
            )
            assert alumni_requests.status_code == 200, alumni_requests.text
            assert first_id in {item["id"] for item in alumni_requests.json()}
            other_requests = client.get(
                "/api/v1/alumni/mentorship-requests?limit=100",
                headers=other_alumni_headers,
            )
            assert other_requests.status_code == 200
            assert first_id not in {
                item["id"] for item in other_requests.json()
            }
            assert client.post(
                f"/api/v1/alumni/mentorship-requests/{first_id}/accept",
                headers=accepting_headers,
            ).status_code == 403
            accepted = client.post(
                f"/api/v1/alumni/mentorship-requests/{first_id}/accept",
                headers=alumni_headers,
            )
            assert accepted.status_code == 200, accepted.text
            assert accepted.json()["status"] == "ACCEPTED"
            student_requests = client.get(
                "/api/v1/alumni/mentorship-requests?limit=100",
                headers=accepting_headers,
            )
            assert (
                next(item for item in student_requests.json() if item["id"] == first_id)["status"]
                == "ACCEPTED"
            )

            second_request = client.post(
                "/api/v1/alumni/mentorship-requests",
                headers=rejecting_headers,
                json={
                    "alumni_id": str(alumni_id),
                    "message": "I would appreciate feedback on my portfolio.",
                },
            )
            assert second_request.status_code == 201, second_request.text
            second_id = second_request.json()["id"]
            rejected = client.post(
                f"/api/v1/alumni/mentorship-requests/{second_id}/reject",
                headers=alumni_headers,
            )
            assert rejected.status_code == 200, rejected.text
            assert rejected.json()["status"] == "REJECTED"
            rejected_student_requests = client.get(
                "/api/v1/alumni/mentorship-requests?limit=100",
                headers=rejecting_headers,
            )
            assert (
                next(
                    item for item in rejected_student_requests.json()
                    if item["id"] == second_id
                )["status"]
                == "REJECTED"
            )

            third_request = client.post(
                "/api/v1/alumni/mentorship-requests",
                headers=cancelling_headers,
                json={
                    "alumni_id": str(alumni_id),
                    "message": "I want to discuss career options.",
                },
            )
            assert third_request.status_code == 201, third_request.text
            third_id = third_request.json()["id"]
            cancelled = client.delete(
                f"/api/v1/alumni/mentorship-requests/{third_id}",
                headers=cancelling_headers,
            )
            assert cancelled.status_code == 200, cancelled.text
            assert cancelled.json()["status"] == "CANCELLED"
            assert client.delete(
                f"/api/v1/alumni/mentorship-requests/{first_id}",
                headers=accepting_headers,
            ).status_code == 409
            assert client.delete(
                f"/api/v1/alumni/mentorship-requests/{second_id}",
                headers=rejecting_headers,
            ).status_code == 409
            assert client.delete(
                f"/api/v1/alumni/mentorship-requests/{third_id}",
                headers=rejecting_headers,
            ).status_code == 404
    finally:
        engine.dispose()
