"""Initialize the DB and seed three demo accounts.

Demo credentials:
  Student: student.demo@example.com / T2SDemo-Student-2026!
  Teacher: teacher.demo@example.com / T2SDemo-Teacher-2026!
  Alumni:  alumni.demo@example.com  / T2SDemo-Alumni-2026!

Set T2S_SEED_DEMO_ACCOUNTS=true to opt into seeding demo accounts in any
environment (including production). Without this opt-in, seeding is a no-op
to avoid accidentally deploying hardcoded demo credentials.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import (
    MembershipRole,
    OpportunityStatus,
    OpportunityType,
    ProjectStatus,
    ProjectVisibility,
    RoomVisibility,
    SubmissionStatus,
    TaskDifficulty,
    TaskStatus,
    TeamMembershipRole,
    TeamMembershipStatus,
    TeamVisibility,
    UserRole,
)
from app.db.session import create_db_engine
from app.models import (
    AlumniProfile,
    Interest,
    Opportunity,
    Project,
    RoomMembership,
    Skill,
    StudentProfile,
    Submission,
    Task,
    TeacherProfile,
    Team,
    TeamMembership,
    TechnicalRoom,
    User,
    UserInterest,
    UserSkill,
)
from app.security.passwords import hash_password


DEMO_ACCOUNTS = (
    ("student.demo@example.com", "T2SDemo-Student-2026!", "Jordan Student", UserRole.STUDENT),
    ("teacher.demo@example.com", "T2SDemo-Teacher-2026!", "Taylor Teacher", UserRole.TEACHER),
    ("alumni.demo@example.com", "T2SDemo-Alumni-2026!", "Alex Alumni", UserRole.ALUMNI),
)


def _should_seed_demo_accounts() -> bool:
    import os

    return os.environ.get("T2S_SEED_DEMO_ACCOUNTS", "").lower() == "true"


def _user(db: Session, email: str, password: str, name: str, role: UserRole) -> tuple[User, bool]:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, full_name=name, password_hash=hash_password(password), role=role)
        db.add(user)
        db.flush()
    elif user.role != role:
        raise RuntimeError(f"Demo email {email} is already assigned to another role.")
    else:
        return user, False
    user.is_active = True
    user.is_verified = True
    return user, True


def _skill(db: Session, user: User, name: str) -> None:
    normalized = name.casefold()
    item = db.scalar(select(Skill).where(Skill.normalized_name == normalized))
    if item is None:
        item = Skill(name=name, normalized_name=normalized)
        db.add(item)
        db.flush()
    if db.get(UserSkill, (user.id, item.id)) is None:
        db.add(UserSkill(user_id=user.id, skill_id=item.id))


def _interest(db: Session, user: User, name: str) -> None:
    normalized = name.casefold()
    item = db.scalar(select(Interest).where(Interest.normalized_name == normalized))
    if item is None:
        item = Interest(name=name, normalized_name=normalized)
        db.add(item)
        db.flush()
    if db.get(UserInterest, (user.id, item.id)) is None:
        db.add(UserInterest(user_id=user.id, interest_id=item.id))


def seed_demo_accounts(settings: Settings | None = None) -> dict[str, int]:
    if not _should_seed_demo_accounts():
        raise RuntimeError("Set T2S_SEED_DEMO_ACCOUNTS=true to explicitly enable demo seeding.")
    settings = settings or Settings()
    database_url = settings.database_url.get_secret_value() if settings.database_url else ""
    if not database_url:
        raise RuntimeError("Demo accounts require a configured DATABASE_URL.")

    is_sqlite = database_url.startswith("sqlite:")
    if settings.is_production and not database_url.startswith(("postgresql:", "postgresql+")):
        raise RuntimeError("Production demo seeding requires a PostgreSQL DATABASE_URL.")
    if not settings.is_production and not is_sqlite:
        raise RuntimeError("Local demo account seeding requires a SQLite DATABASE_URL.")

    engine = create_db_engine(settings)
    try:
        # Local development retains its migration behavior, but migrations must use
        # the exact SQLite engine selected above rather than re-reading .env URLs.
        # Production schema changes remain a separate deployment operation.
        if is_sqlite:
            from alembic import command
            from alembic.config import Config

            root = Path(__file__).resolve().parents[1]
            alembic_cfg = Config(str(root / "alembic.ini"))
            alembic_cfg.set_main_option("script_location", str(root / "alembic"))
            with engine.connect() as connection:
                alembic_cfg.attributes["connection"] = connection
                command.upgrade(alembic_cfg, "head")

        with Session(engine) as db, db.begin():
            created_users = 0
            skipped_users = 0
            db.info["seed_created_records"] = 0

            @event.listens_for(db, "before_flush")
            def _count_created_records(session, _flush_context, _instances):
                session.info["seed_created_records"] += len(session.new)

            student, created = _user(db, *DEMO_ACCOUNTS[0])
            created_users += created
            skipped_users += not created
            teacher, created = _user(db, *DEMO_ACCOUNTS[1])
            created_users += created
            skipped_users += not created
            alumni, created = _user(db, *DEMO_ACCOUNTS[2])
            created_users += created
            skipped_users += not created
            db.flush()

            if db.scalar(select(StudentProfile).where(StudentProfile.user_id == student.id)) is None:
                db.add(StudentProfile(
                    user_id=student.id,
                    department="Computer Science",
                    academic_year=3,
                    semester="Spring",
                    technical_background="Building web applications with Python and TypeScript.",
                    bio="A computer science student focused on applied machine learning and accessible tools.",
                    learning_goals="Improve backend API design, data analysis, and collaborative software delivery.",
                    skills_discoverable=True,
                ))
            if db.scalar(select(TeacherProfile).where(TeacherProfile.user_id == teacher.id)) is None:
                db.add(TeacherProfile(
                    user_id=teacher.id,
                    department="Computer Science",
                    designation="Lecturer",
                    introduction="Supports student teams building reliable software and data projects.",
                    areas_of_expertise="Backend engineering, databases, and software testing.",
                    research_interests="Responsible AI and educational technology.",
                    mentorship_interests="Student project mentoring and research preparation.",
                ))
            if db.scalar(select(AlumniProfile).where(AlumniProfile.user_id == alumni.id)) is None:
                db.add(AlumniProfile(
                    user_id=alumni.id,
                    graduation_year=2021,
                    graduation_program="Computer Science",
                    professional_background="Software engineering and early-stage product development.",
                    current_professional_field="Software Engineering",
                    job_title="Senior Software Engineer",
                    company="Northstar Labs",
                    bio="T2S graduate interested in mentoring students and sharing practical career guidance.",
                    mentorship_available=True,
                ))

            for name in ("Python", "TypeScript", "SQL", "Data Analysis"):
                _skill(db, student, name)
            for name in ("Machine Learning", "Educational Technology"):
                _interest(db, student, name)

            room = db.scalar(select(TechnicalRoom).where(TechnicalRoom.slug == "demo-applied-data-lab"))
            if room is None:
                room = TechnicalRoom(
                    owner_id=teacher.id,
                    name="Applied Data Lab",
                    slug="demo-applied-data-lab",
                    description="A sample room for practical data and software projects.",
                    topic="Data Engineering",
                    visibility=RoomVisibility.PUBLIC,
                )
                db.add(room)
                db.flush()
            membership = db.scalar(select(RoomMembership).where(
                RoomMembership.room_id == room.id, RoomMembership.user_id == student.id
            ))
            if membership is None:
                db.add(RoomMembership(room_id=room.id, user_id=student.id, role=MembershipRole.MEMBER, is_active=True))

            task = db.scalar(select(Task).where(Task.room_id == room.id, Task.title == "Build a data quality report"))
            if task is None:
                task = Task(
                    room_id=room.id,
                    creator_id=teacher.id,
                    title="Build a data quality report",
                    description="Inspect a small dataset and summarize validation results.",
                    instructions="Document missing values, invalid formats, and three practical cleanup steps.",
                    difficulty=TaskDifficulty.BEGINNER,
                    status=TaskStatus.PUBLISHED,
                    starts_at=datetime.now(UTC) - timedelta(days=1),
                    due_at=datetime.now(UTC) + timedelta(days=30),
                    max_score=100,
                    allow_resubmission=True,
                    max_attempts=3,
                )
                db.add(task)
                db.flush()
            submission = db.scalar(select(Submission).where(
                Submission.task_id == task.id, Submission.user_id == student.id,
                Submission.attempt_number == 1,
            ))
            if submission is None:
                db.add(Submission(
                    task_id=task.id,
                    user_id=student.id,
                    content="Reviewed required fields, flagged inconsistent date formats, and drafted a cleanup checklist.",
                    attempt_number=1,
                    status=SubmissionStatus.SUBMITTED,
                    submitted_at=datetime.now(UTC),
                ))

            team = db.scalar(select(Team).where(Team.name == "Demo Product Team", Team.owner_id == student.id))
            if team is None:
                team = Team(
                    owner_id=student.id,
                    name="Demo Product Team",
                    description="A sample team spanning software, teaching, and industry experience.",
                    visibility=TeamVisibility.PUBLIC,
                )
                db.add(team)
                db.flush()
                db.add(TeamMembership(team_id=team.id, user_id=student.id, role=TeamMembershipRole.OWNER, status=TeamMembershipStatus.ACTIVE))
            for member in (teacher, alumni):
                if db.scalar(select(TeamMembership).where(TeamMembership.team_id == team.id, TeamMembership.user_id == member.id)) is None:
                    db.add(TeamMembership(team_id=team.id, user_id=member.id, role=TeamMembershipRole.MEMBER, status=TeamMembershipStatus.ACTIVE))

            project = db.scalar(select(Project).where(Project.owner_id == student.id, Project.title == "Campus Resource Finder"))
            if project is None:
                db.add(Project(
                    owner_id=student.id,
                    team_id=team.id,
                    title="Campus Resource Finder",
                    description="A sample project that helps students discover campus study resources.",
                    objectives="Practice data modeling, API design, and accessible search interfaces.",
                    project_type="Web application",
                    visibility=ProjectVisibility.PUBLIC,
                    status=ProjectStatus.ACTIVE,
                ))

            opportunities = (
                ("Junior Data Analyst Internship", OpportunityType.INTERNSHIP, "Northstar Labs", alumni.id),
                ("Applied Learning Analytics Research", OpportunityType.RESEARCH, "T2S Learning Lab", teacher.id),
            )
            for title, kind, organization, owner_id in opportunities:
                opportunity = db.scalar(select(Opportunity).where(Opportunity.title == title, Opportunity.owner_id == owner_id))
                if opportunity is None:
                    db.add(Opportunity(
                        owner_id=owner_id,
                        title=title,
                        description="A development sample listing for testing opportunity discovery and application flows.",
                        opportunity_type=kind,
                        organization=organization,
                        location="Remote",
                        application_url="https://example.com/opportunities",
                        deadline=datetime.now(UTC) + timedelta(days=45),
                        status=OpportunityStatus.PUBLISHED,
                    ))

            db.flush()
            sample_records_created = db.info["seed_created_records"] - created_users
            return {"accounts_created": created_users, "accounts_skipped": skipped_users,
                    "sample_records_created": sample_records_created}
    finally:
        engine.dispose()


def main() -> int:
    summary = seed_demo_accounts()
    print("Demo account seed complete.")
    print(f"Accounts created: {summary['accounts_created']}; skipped: {summary['accounts_skipped']}")
    print(f"Sample records created: {summary['sample_records_created']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
