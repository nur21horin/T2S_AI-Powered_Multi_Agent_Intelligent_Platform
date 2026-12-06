from __future__ import annotations

from uuid import UUID

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import ProjectStatus, ProjectVisibility, StudentPortfolioRecordType, UserRole
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.alumni import CareerGuidance
from app.models.project import Project
from app.models.profile import StudentProfile
from app.models.skill import Skill, UserSkill
from app.models.student_record import StudentPortfolioRecord
from app.models.user import User
from app.schemas.alumni import (
    LeaderboardEntry,
    LeaderboardResponse,
    StudentLeaderboardProfile,
    StudentPortfolioRecordRead,
    StudentProjectRead,
)
from app.utils.pagination import Pagination


class LeaderboardService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_students(
        self,
        actor: User,
        *,
        ranking: str,
        page: Pagination,
        department: str | None = None,
        skill: str | None = None,
        min_cgpa: float | None = None,
        max_cgpa: float | None = None,
        graduation_year: int | None = None,
        search: str | None = None,
    ) -> LeaderboardResponse:
        self._require_alumni(actor)
        ranked = self._ranked_students()
        filters = self._filters(
            ranked,
            department=department,
            skill=skill,
            min_cgpa=min_cgpa,
            max_cgpa=max_cgpa,
            graduation_year=graduation_year,
            search=search,
        )
        rank_column = ranked.c.academic_rank if ranking == "academic" else ranked.c.skill_activity_rank
        score_order = rank_column.asc()
        total = int(self.db.scalar(select(func.count()).select_from(ranked).where(*filters)) or 0)
        top_rows = self.db.execute(
            select(ranked)
            .where(*filters)
            .order_by(score_order, ranked.c.full_name, ranked.c.user_id)
            .limit(3)
        ).mappings().all()
        rows = self.db.execute(
            select(ranked)
            .where(*filters)
            .order_by(score_order, ranked.c.full_name, ranked.c.user_id)
            .offset(page.offset)
            .limit(page.limit)
        ).mappings().all()
        skills = self._skills_for([row["user_id"] for row in (*top_rows, *rows)])
        return LeaderboardResponse(
            ranking=ranking,
            page=page.page,
            limit=page.limit,
            total=total,
            top_three=[self._entry(row, skills, ranking) for row in top_rows],
            entries=[self._entry(row, skills, ranking) for row in rows],
        )

    def get_student(self, actor: User, student_id: UUID) -> StudentLeaderboardProfile:
        if actor.role not in {UserRole.ALUMNI, UserRole.ADMIN, UserRole.STUDENT}:
            raise ForbiddenError("Student profiles are not available to this account.")
        student = self.db.execute(
            select(User, StudentProfile)
            .join(StudentProfile, StudentProfile.user_id == User.id)
            .where(
                User.id == student_id,
                User.role == UserRole.STUDENT,
                User.is_active.is_(True),
                User.is_verified.is_(True),
            )
        ).first()
        if student is None:
            raise NotFoundError("Student profile not found.")
        user, profile = student
        is_owner = actor.id == student_id
        if not is_owner and not profile.leaderboard_visible:
            raise NotFoundError("Student profile not found.")

        ranked = self._ranked_students()
        rank = self.db.execute(
            select(ranked.c.academic_rank, ranked.c.skill_activity_rank, ranked.c.skill_activity_score)
            .where(ranked.c.user_id == student_id)
        ).first()
        public_projects = Project.visibility == ProjectVisibility.PUBLIC
        project_query = select(Project).where(
            Project.owner_id == student_id,
            Project.status != ProjectStatus.ARCHIVED,
        )
        if not is_owner:
            project_query = project_query.where(public_projects) if profile.projects_public else project_query.where(False)
        projects = list(
            self.db.scalars(project_query.order_by(Project.created_at.desc(), Project.id))
        )
        records = []
        if is_owner or profile.records_public:
            records = list(
                self.db.scalars(
                    select(StudentPortfolioRecord)
                    .where(StudentPortfolioRecord.user_id == student_id)
                    .order_by(StudentPortfolioRecord.occurred_at.desc(), StudentPortfolioRecord.id)
                )
            )
        achievements = self._records(records, StudentPortfolioRecordType.ACHIEVEMENT)
        courses = self._records(records, StudentPortfolioRecordType.COURSE)
        activities = self._records(records, StudentPortfolioRecordType.ACTIVITY)
        skills = self._skills_for([student_id]).get(student_id, []) if is_owner or profile.skills_public else []
        education_visible = is_owner or profile.education_public
        return StudentLeaderboardProfile(
            user_id=user.id,
            full_name=user.full_name,
            department=profile.department if education_visible else None,
            graduation_year=profile.graduation_year if education_visible else None,
            academic_year=profile.academic_year if education_visible else None,
            semester=profile.semester if education_visible else None,
            cgpa=float(profile.cgpa) if (is_owner or profile.cgpa_public) and profile.cgpa is not None else None,
            bio=profile.bio if is_owner or profile.profile_public else None,
            skills=skills,
            projects=[
                StudentProjectRead(
                    id=project.id,
                    title=project.title,
                    description=project.description,
                    project_type=project.project_type,
                    status=project.status.value,
                )
                for project in projects
            ],
            achievements=achievements,
            courses=courses,
            activities=activities,
            academic_rank=rank.academic_rank if rank else None,
            skill_activity_rank=rank.skill_activity_rank if rank else None,
            skill_activity_score=rank.skill_activity_score if rank else 0,
        )

    def _ranked_students(self):
        skill_count = (
            select(func.count(UserSkill.skill_id))
            .where(UserSkill.user_id == User.id)
            .correlate(User)
            .scalar_subquery()
        )
        project_count = (
            select(func.count(Project.id))
            .where(
                Project.owner_id == User.id,
                Project.visibility == ProjectVisibility.PUBLIC,
                Project.status != ProjectStatus.ARCHIVED,
            )
            .correlate(User)
            .scalar_subquery()
        )
        achievements = self._record_count(User.id, StudentPortfolioRecordType.ACHIEVEMENT)
        courses = self._record_count(User.id, StudentPortfolioRecordType.COURSE)
        activities = self._record_count(User.id, StudentPortfolioRecordType.ACTIVITY)
        score = skill_count + 2 * project_count + achievements + courses + activities
        return (
            select(
                User.id.label("user_id"),
                User.full_name.label("full_name"),
                case(
                    (StudentProfile.education_public.is_(True), StudentProfile.department),
                    else_=None,
                ).label("department"),
                case(
                    (StudentProfile.education_public.is_(True), StudentProfile.graduation_year),
                    else_=None,
                ).label("graduation_year"),
                case(
                    (StudentProfile.cgpa_public.is_(True), StudentProfile.cgpa),
                    else_=None,
                ).label("cgpa"),
                skill_count.label("skill_count"),
                project_count.label("project_count"),
                achievements.label("achievement_count"),
                courses.label("course_count"),
                activities.label("activity_count"),
                score.label("skill_activity_score"),
                func.rank()
                .over(order_by=case(
                    (StudentProfile.cgpa_public.is_(True), StudentProfile.cgpa),
                    else_=None,
                ).desc().nulls_last())
                .label("academic_rank"),
                func.rank().over(order_by=score.desc()).label("skill_activity_rank"),
            )
            .select_from(User)
            .join(StudentProfile, StudentProfile.user_id == User.id)
            .where(
                User.role == UserRole.STUDENT,
                User.is_active.is_(True),
                User.is_verified.is_(True),
                StudentProfile.leaderboard_visible.is_(True),
            )
            .subquery()
        )

    @staticmethod
    def _record_count(user_id, record_type: StudentPortfolioRecordType):
        return (
            select(func.count(StudentPortfolioRecord.id))
            .where(
                StudentPortfolioRecord.user_id == user_id,
                StudentPortfolioRecord.record_type == record_type,
            )
            .correlate(User)
            .scalar_subquery()
        )

    def _filters(
        self,
        ranked,
        *,
        department: str | None,
        skill: str | None,
        min_cgpa: float | None,
        max_cgpa: float | None,
        graduation_year: int | None,
        search: str | None,
    ) -> list:
        filters = []
        if department:
            filters.append(ranked.c.department.ilike(self._pattern(department)))
        if skill:
            matching_users = select(UserSkill.user_id).join(
                Skill, Skill.id == UserSkill.skill_id
            ).where(
                UserSkill.user_id == ranked.c.user_id,
                Skill.normalized_name == " ".join(skill.casefold().split()),
            )
            filters.append(matching_users.exists())
        if min_cgpa is not None:
            filters.append(ranked.c.cgpa >= min_cgpa)
        if max_cgpa is not None:
            filters.append(ranked.c.cgpa <= max_cgpa)
        if graduation_year is not None:
            filters.append(ranked.c.graduation_year == graduation_year)
        if search:
            pattern = self._pattern(search)
            filters.append(
                or_(
                    ranked.c.full_name.ilike(pattern),
                    ranked.c.department.ilike(pattern),
                )
            )
        return filters

    def _skills_for(self, user_ids: list[UUID]) -> dict[UUID, list[str]]:
        if not user_ids:
            return {}
        result: dict[UUID, list[str]] = {user_id: [] for user_id in user_ids}
        rows = self.db.execute(
            select(UserSkill.user_id, Skill.name)
            .join(Skill, Skill.id == UserSkill.skill_id)
            .join(StudentProfile, StudentProfile.user_id == UserSkill.user_id)
            .where(UserSkill.user_id.in_(user_ids))
            .where(StudentProfile.skills_public.is_(True))
            .order_by(Skill.name)
        ).all()
        for user_id, name in rows:
            result[user_id].append(name)
        return result

    @staticmethod
    def _entry(row, skills: dict[UUID, list[str]], ranking: str) -> LeaderboardEntry:
        return LeaderboardEntry(
            user_id=row["user_id"],
            full_name=row["full_name"],
            department=row["department"],
            graduation_year=row["graduation_year"],
            cgpa=float(row["cgpa"]) if row["cgpa"] is not None else None,
            rank=row["academic_rank"] if ranking == "academic" else row["skill_activity_rank"],
            skill_activity_score=row["skill_activity_score"],
            skill_count=row["skill_count"],
            project_count=row["project_count"],
            achievement_count=row["achievement_count"],
            course_count=row["course_count"],
            activity_count=row["activity_count"],
            skills=skills.get(row["user_id"], []),
        )

    @staticmethod
    def _records(
        records: list[StudentPortfolioRecord], record_type: StudentPortfolioRecordType
    ) -> list[StudentPortfolioRecordRead]:
        return [
            StudentPortfolioRecordRead(
                id=record.id,
                record_type=record.record_type,
                title=record.title,
                description=record.description,
                source=record.source,
                status=record.status,
                occurred_at=record.occurred_at,
            )
            for record in records
            if record.record_type == record_type
        ]

    @staticmethod
    def _pattern(value: str) -> str:
        escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return f"%{escaped}%"

    @staticmethod
    def _require_alumni(actor: User) -> None:
        if actor.role not in {UserRole.ALUMNI, UserRole.ADMIN}:
            raise ForbiddenError("The student leaderboard is available to alumni only.")
