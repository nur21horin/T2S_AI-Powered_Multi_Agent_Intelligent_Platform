from __future__ import annotations

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models
from app.api.deps import get_current_user, get_db
from app.core.enums import UserRole
from app.db.base import Base
from app.main import create_app
from app.models.user import User
from app.security.passwords import hash_password
from app.services.ai_tools_service import AIToolsService


@pytest.fixture
def profile_api(settings) -> Iterator[tuple[TestClient, Session, dict[str, User], User]]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    db = session_factory()
    owner = User(
        email=f"profile-{uuid4().hex}@example.test",
        full_name="Taylor Student",
        password_hash=hash_password("profile-test-password"),
        role=UserRole.STUDENT,
        is_active=True,
        is_verified=True,
    )
    other = User(
        email=f"profile-other-{uuid4().hex}@example.test",
        full_name="Another Student",
        password_hash=hash_password("profile-test-password"),
        role=UserRole.STUDENT,
        is_active=True,
        is_verified=True,
    )
    db.add_all([owner, other])
    db.commit()
    users = {"current": owner, "owner": owner}
    app = create_app(settings)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: users["current"]
    with TestClient(app) as client:
        try:
            yield client, db, users, other
        finally:
            app.dependency_overrides.clear()
            db.close()
            engine.dispose()


def _create_profile(client: TestClient, **values):
    response = client.put("/api/v1/profiles/me", json={"department": "Computer Science", **values})
    assert response.status_code == 200, response.text
    return response.json()


def test_extended_student_profile_fields_persist(profile_api):
    client, db, _users, _other = profile_api
    profile = _create_profile(
        client,
        headline="CS student focused on accessible systems",
        university="North Coast University",
        location="Toronto, Canada",
        degree="BSc",
        major="Computer Science",
        start_year=2023,
        graduation_year=2027,
        cgpa=3.72,
        bio="I build small tools for campus communities.",
        career_goals="Work on developer tools.",
        profile_picture_url="https://images.example.test/student.jpg",
        cover_image_url="https://images.example.test/campus.jpg",
        orcid_url="https://orcid.org/0000-0002-1825-0097",
        google_scholar_url="https://scholar.google.com/citations?user=student",
    )

    db.expire_all()
    loaded = client.get("/api/v1/profiles/me")

    assert loaded.status_code == 200
    assert loaded.json()["id"] == profile["id"]
    assert loaded.json()["headline"] == "CS student focused on accessible systems"
    assert loaded.json()["university"] == "North Coast University"
    assert loaded.json()["career_goals"] == "Work on developer tools."
    assert loaded.json()["cgpa_public"] is False
    assert loaded.json()["profile_public"] is False


def test_first_visit_can_create_an_empty_private_student_profile(profile_api):
    client, _db, _users, _other = profile_api

    response = client.put("/api/v1/profiles/me", json={})

    assert response.status_code == 200, response.text
    assert response.json()["profile_type"] == "student"
    assert response.json()["profile_public"] is False
    assert response.json()["cgpa_public"] is False


def test_experience_publication_and_record_crud_is_owner_scoped(profile_api):
    client, _db, users, other = profile_api
    _create_profile(client)
    experience = client.post("/api/v1/profiles/me/experiences", json={
        "experience_type": "internship",
        "organization": "Campus Computing Lab",
        "position": "Student developer",
        "employment_type": "internship",
        "start_date": "2025-05-01",
        "description": "Maintained internal tools.",
    })
    assert experience.status_code == 201, experience.text
    experience_id = experience.json()["id"]
    assert client.get("/api/v1/profiles/me/experiences").json()[0]["organization"] == "Campus Computing Lab"
    assert client.patch(f"/api/v1/profiles/me/experiences/{experience_id}", json={
        "position": "Research software assistant",
    }).json()["position"] == "Research software assistant"

    publication = client.post("/api/v1/profiles/me/publications", json={
        "title": "A Student Systems Study",
        "doi": "10.1234/student.2026.1",
        "venue": "Campus Computing Review",
        "published_at": "2026-03-10",
    })
    assert publication.status_code == 201, publication.text
    publication_id = publication.json()["id"]
    assert client.patch(f"/api/v1/profiles/me/publications/{publication_id}", json={
        "research_project": "Campus tools study",
    }).json()["research_project"] == "Campus tools study"

    certificate = client.post("/api/v1/profiles/me/records", json={
        "record_type": "CERTIFICATION",
        "title": "Cloud Fundamentals",
        "issuing_organization": "Example Institute",
        "credential_url": "https://credentials.example.test/abc",
        "occurred_at": "2026-02-01",
    })
    assert certificate.status_code == 201, certificate.text
    certificate_id = certificate.json()["id"]

    users["current"] = other
    assert client.patch(f"/api/v1/profiles/me/experiences/{experience_id}", json={"position": "Other"}).status_code == 404
    assert client.delete(f"/api/v1/profiles/me/publications/{publication_id}").status_code == 404
    assert client.delete(f"/api/v1/profiles/me/records/{certificate_id}").status_code == 404

    users["current"] = users["owner"]
    assert client.delete(f"/api/v1/profiles/me/experiences/{experience_id}").status_code == 204
    assert client.delete(f"/api/v1/profiles/me/publications/{publication_id}").status_code == 204
    assert client.patch(f"/api/v1/profiles/me/records/{certificate_id}", json={
        "description": "Updated credential record",
    }).status_code == 200
    assert len(client.get("/api/v1/profiles/me/records").json()) == 1
    assert client.delete(f"/api/v1/profiles/me/records/{certificate_id}").status_code == 204


def test_public_profile_obeys_section_and_cgpa_visibility(profile_api):
    client, _db, _users, _other = profile_api
    profile = _create_profile(
        client,
        headline="Student researcher",
        university="North Coast University",
        degree="BSc",
        major="Computer Science",
        graduation_year=2027,
        cgpa=3.8,
        bio="Interested in reliable software.",
        leaderboard_visible=True,
        profile_public=True,
    )
    client.put("/api/v1/profiles/me/skills", json={"names": ["Python"]})
    skills = client.get("/api/v1/profiles/me/skills/details").json()
    client.patch(f"/api/v1/profiles/me/skills/{skills[0]['skill_id']}/details", json={
        "category": "Programming",
        "proficiency": "advanced",
    })

    public = client.get(f"/api/v1/profiles/{profile['user_id']}/public")
    assert public.status_code == 200, public.text
    assert public.json()["university"] is None
    assert public.json()["cgpa"] is None
    assert public.json()["skills"] == []
    assert public.headers["cache-control"] == "private, no-store"

    _client, _db, users, other = profile_api
    users["current"] = other
    leaderboard_profile = client.get(f"/api/v1/leaderboard/students/{profile['user_id']}")
    assert leaderboard_profile.status_code == 200
    assert leaderboard_profile.json()["cgpa"] is None
    assert leaderboard_profile.json()["department"] is None
    assert leaderboard_profile.json()["skills"] == []
    users["current"] = users["owner"]

    saved = client.put("/api/v1/profiles/me", json={
        "education_public": True, "cgpa_public": True, "skills_public": True,
    })
    assert saved.status_code == 200
    public = client.get(f"/api/v1/profiles/{profile['user_id']}/public")
    assert public.json()["cgpa"] == 3.8
    assert public.json()["skills"][0]["proficiency"] == "advanced"
    users["current"] = other
    leaderboard_profile = client.get(f"/api/v1/leaderboard/students/{profile['user_id']}")
    assert leaderboard_profile.json()["department"] == "Computer Science"
    assert leaderboard_profile.json()["skills"] == ["Python"]


def test_legacy_cross_user_profile_requires_public_profile_opt_in(profile_api):
    client, _db, users, other = profile_api
    profile = _create_profile(
        client,
        bio="Visible only after public profile opt-in.",
        leaderboard_visible=True,
        profile_public=False,
    )

    users["current"] = other
    assert client.get(f"/api/v1/profiles/{profile['user_id']}").status_code == 404
    users["current"] = users["owner"]
    saved = client.put("/api/v1/profiles/me", json={"profile_public": True})
    assert saved.status_code == 200
    users["current"] = other
    public = client.get(f"/api/v1/profiles/{profile['user_id']}")
    assert public.status_code == 200
    assert public.json()["bio"] == "Visible only after public profile opt-in."


def test_project_profile_fields_persist_through_existing_project_api(profile_api):
    client, _db, _users, _other = profile_api
    response = client.post("/api/v1/projects", json={
        "title": "Campus Transit Planner",
        "description": "A student-built transit schedule viewer.",
        "project_type": "software",
        "technologies": ["TypeScript", "Next.js"],
        "github_url": "https://github.com/student/transit-planner",
        "live_demo_url": "https://transit.example.test",
        "image_url": "https://images.example.test/transit.png",
        "contributors": ["Taylor Student", "Jordan Lee"],
        "visibility": "PUBLIC",
        "status": "ACTIVE",
    })
    assert response.status_code == 201, response.text
    assert response.json()["technologies"] == ["TypeScript", "Next.js"]
    assert response.json()["contributors"] == ["Taylor Student", "Jordan Lee"]


def test_ai_tools_receive_saved_professional_profile_and_skill_details(profile_api):
    client, db, users, _other = profile_api
    _create_profile(
        client,
        headline="Student interested in data visualization",
        university="North Coast University",
        career_goals="Build accessible analytics tools.",
    )
    client.put("/api/v1/profiles/me/skills", json={"names": ["Python"]})
    skill = client.get("/api/v1/profiles/me/skills/details").json()[0]
    client.patch(f"/api/v1/profiles/me/skills/{skill['skill_id']}/details", json={
        "category": "Programming",
        "proficiency": "advanced",
    })

    profile_tool = AIToolsService(db, users["current"]).get_student_profile()
    skills_tool = AIToolsService(db, users["current"]).get_student_skills()

    assert profile_tool["success"] is True
    assert profile_tool["data"]["profile"]["university"] == "North Coast University"
    assert profile_tool["data"]["profile"]["career_goals"] == "Build accessible analytics tools."
    assert skills_tool["data"]["skill_details"][0]["proficiency"] == "advanced"