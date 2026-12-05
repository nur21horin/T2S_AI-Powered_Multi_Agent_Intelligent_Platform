from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.core.enums import (
    CareerGuidanceStatus,
    CareerGuidanceTopic,
    MentorshipStatus,
    OpportunityStatus,
    UserRole,
)
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.alumni import CareerGuidance, MentorshipRequest
from app.models.opportunity import Opportunity
from app.models.profile import AlumniProfile
from app.models.skill import Skill, UserSkill
from app.models.user import User
from app.schemas.alumni import (
    AlumniDashboardStats,
    GuidanceCreate,
    GuidanceRead,
    GuidanceUpdate,
    MentorRead,
    MentorshipRequestCreate,
    MentorshipRequestRead,
)
from app.utils.pagination import Pagination


class AlumniService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def dashboard(self, actor: User) -> AlumniDashboardStats:
        self._require_alumni(actor)
        owner_id = actor.id
        return AlumniDashboardStats(
            total_opportunities=self._count(
                select(func.count(Opportunity.id)).where(Opportunity.owner_id == owner_id)
            ),
            active_opportunities=self._count(
                select(func.count(Opportunity.id)).where(
                    Opportunity.owner_id == owner_id,
                    Opportunity.status == OpportunityStatus.PUBLISHED,
                )
            ),
            mentorship_requests=self._count(
                select(func.count(MentorshipRequest.id)).where(
                    MentorshipRequest.alumni_id == owner_id
                )
            ),
            pending_requests=self._count(
                select(func.count(MentorshipRequest.id)).where(
                    MentorshipRequest.alumni_id == owner_id,
                    MentorshipRequest.status == MentorshipStatus.PENDING,
                )
            ),
            published_guidance=self._count(
                select(func.count(CareerGuidance.id)).where(
                    CareerGuidance.alumni_id == owner_id,
                    CareerGuidance.status == CareerGuidanceStatus.PUBLISHED,
                )
            ),
        )

    def list_mentors(self, actor: User, page: Pagination) -> list[MentorRead]:
        if actor.role != UserRole.STUDENT:
            raise ForbiddenError("Mentor discovery is available to students only.")
        rows = self.db.execute(
            select(User, AlumniProfile)
            .join(AlumniProfile, AlumniProfile.user_id == User.id)
            .where(
                User.role == UserRole.ALUMNI,
                User.is_active.is_(True),
                User.is_verified.is_(True),
                AlumniProfile.mentorship_available.is_(True),
            )
            .order_by(User.full_name, User.id)
            .offset(page.offset)
            .limit(page.limit)
        ).all()
        skills = self._mentor_skills([user.id for user, _ in rows])
        return [
            self._mentor_read(user, profile, skills.get(user.id, []))
            for user, profile in rows
        ]

    def get_mentor(self, actor: User, alumni_id: UUID) -> MentorRead:
        if actor.role != UserRole.STUDENT:
            raise ForbiddenError("Mentor discovery is available to students only.")
        row = self.db.execute(
            select(User, AlumniProfile)
            .join(AlumniProfile, AlumniProfile.user_id == User.id)
            .where(
                User.id == alumni_id,
                User.role == UserRole.ALUMNI,
                User.is_active.is_(True),
                User.is_verified.is_(True),
                AlumniProfile.mentorship_available.is_(True),
            )
        ).first()
        if row is None:
            raise NotFoundError("Available alumni mentor not found.")
        user, profile = row
        skills = self._mentor_skills([user.id]).get(user.id, [])
        return self._mentor_read(user, profile, skills)

    def create_mentorship_request(
        self, actor: User, data: MentorshipRequestCreate
    ) -> MentorshipRequestRead:
        if actor.role != UserRole.STUDENT:
            raise ForbiddenError("Only students may request alumni mentorship.")
        mentor = self.db.scalar(
            select(User)
            .join(AlumniProfile, AlumniProfile.user_id == User.id)
            .where(
                User.id == data.alumni_id,
                User.role == UserRole.ALUMNI,
                User.is_active.is_(True),
                User.is_verified.is_(True),
                AlumniProfile.mentorship_available.is_(True),
            )
        )
        if mentor is None:
            raise NotFoundError("Available alumni mentor not found.")
        request = MentorshipRequest(
            student_id=actor.id,
            alumni_id=mentor.id,
            message=data.message,
        )
        self.db.add(request)
        try:
            self.db.commit()
            self.db.refresh(request)
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("A pending mentorship request already exists.") from None
        return self._mentorship_read(request, actor.full_name, mentor.full_name)

    def list_mentorship_requests(self, actor: User, page: Pagination) -> list[MentorshipRequestRead]:
        student = aliased(User)
        alumni = aliased(User)
        query = (
            select(MentorshipRequest, student.full_name, alumni.full_name)
            .join(student, student.id == MentorshipRequest.student_id)
            .join(alumni, alumni.id == MentorshipRequest.alumni_id)
        )
        if actor.role == UserRole.STUDENT:
            query = query.where(MentorshipRequest.student_id == actor.id)
        elif actor.role == UserRole.ALUMNI:
            query = query.where(MentorshipRequest.alumni_id == actor.id)
        else:
            raise ForbiddenError("Mentorship requests are not available to this account.")
        rows = self.db.execute(
            query.order_by(MentorshipRequest.created_at.desc(), MentorshipRequest.id)
            .offset(page.offset)
            .limit(page.limit)
        ).all()
        return [self._mentorship_read(item, student_name, alumni_name) for item, student_name, alumni_name in rows]

    def decide_mentorship_request(
        self, actor: User, request_id: UUID, accept: bool
    ) -> MentorshipRequestRead:
        if actor.role != UserRole.ALUMNI:
            raise ForbiddenError("Only alumni may review mentorship requests.")
        request = self.db.scalar(
            select(MentorshipRequest)
            .where(
                MentorshipRequest.id == request_id,
                MentorshipRequest.alumni_id == actor.id,
            )
            .with_for_update()
        )
        if request is None:
            raise NotFoundError("Mentorship request not found.")
        if request.status != MentorshipStatus.PENDING:
            raise ConflictError("This mentorship request has already been reviewed.")
        request.status = MentorshipStatus.ACCEPTED if accept else MentorshipStatus.REJECTED
        request.responded_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(request)
        student = self.db.get(User, request.student_id)
        return self._mentorship_read(request, student.full_name if student else "Student", actor.full_name)

    def cancel_mentorship_request(
        self, actor: User, request_id: UUID
    ) -> MentorshipRequestRead:
        if actor.role != UserRole.STUDENT:
            raise ForbiddenError("Only students may cancel mentorship requests.")
        request = self.db.scalar(
            select(MentorshipRequest)
            .where(
                MentorshipRequest.id == request_id,
                MentorshipRequest.student_id == actor.id,
            )
            .with_for_update()
        )
        if request is None:
            raise NotFoundError("Mentorship request not found.")
        if request.status != MentorshipStatus.PENDING:
            raise ConflictError("Only pending mentorship requests can be cancelled.")
        request.status = MentorshipStatus.CANCELLED
        request.responded_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(request)
        alumni = self.db.get(User, request.alumni_id)
        return self._mentorship_read(
            request, actor.full_name, alumni.full_name if alumni else "Alumni"
        )

    def list_guidance(self, actor: User, page: Pagination) -> list[GuidanceRead]:
        query = select(CareerGuidance, User.full_name).join(
            User, User.id == CareerGuidance.alumni_id
        )
        if actor.role == UserRole.ALUMNI:
            query = query.where(CareerGuidance.alumni_id == actor.id)
        elif actor.role == UserRole.STUDENT:
            query = query.where(CareerGuidance.status == CareerGuidanceStatus.PUBLISHED)
        else:
            raise ForbiddenError("Career guidance is not available to this account.")
        rows = self.db.execute(
            query.order_by(CareerGuidance.updated_at.desc(), CareerGuidance.id)
            .offset(page.offset)
            .limit(page.limit)
        ).all()
        return [self._guidance_read(item, author) for item, author in rows]

    def create_guidance(self, actor: User, data: GuidanceCreate) -> GuidanceRead:
        self._require_alumni(actor)
        guidance = CareerGuidance(
            alumni_id=actor.id,
            title=data.title,
            content=data.content,
            topic=data.topic,
        )
        self.db.add(guidance)
        self.db.commit()
        self.db.refresh(guidance)
        return self._guidance_read(guidance, actor.full_name)

    def update_guidance(
        self, actor: User, guidance_id: UUID, data: GuidanceUpdate
    ) -> GuidanceRead:
        guidance = self._owned_guidance(actor, guidance_id)
        if guidance.status == CareerGuidanceStatus.PUBLISHED:
            guidance.published_at = None
            guidance.status = CareerGuidanceStatus.DRAFT
        for key, value in data.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(guidance, key, value)
        self.db.commit()
        self.db.refresh(guidance)
        return self._guidance_read(guidance, actor.full_name)

    def publish_guidance(self, actor: User, guidance_id: UUID) -> GuidanceRead:
        guidance = self._owned_guidance(actor, guidance_id)
        guidance.status = CareerGuidanceStatus.PUBLISHED
        guidance.published_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(guidance)
        return self._guidance_read(guidance, actor.full_name)

    def delete_guidance(self, actor: User, guidance_id: UUID) -> None:
        guidance = self._owned_guidance(actor, guidance_id)
        self.db.delete(guidance)
        self.db.commit()

    def _owned_guidance(self, actor: User, guidance_id: UUID) -> CareerGuidance:
        self._require_alumni(actor)
        query = select(CareerGuidance).where(CareerGuidance.id == guidance_id)
        if actor.role != UserRole.ADMIN:
            query = query.where(CareerGuidance.alumni_id == actor.id)
        guidance = self.db.scalar(query.with_for_update())
        if guidance is None:
            raise NotFoundError("Career guidance not found.")
        return guidance

    @staticmethod
    def _require_alumni(actor: User) -> None:
        if actor.role not in {UserRole.ALUMNI, UserRole.ADMIN}:
            raise ForbiddenError("This action is available to alumni only.")

    def _count(self, statement) -> int:
        return int(self.db.scalar(statement) or 0)

    def _mentor_skills(self, alumni_ids: list[UUID]) -> dict[UUID, list[str]]:
        if not alumni_ids:
            return {}
        skills: dict[UUID, list[str]] = {alumni_id: [] for alumni_id in alumni_ids}
        rows = self.db.execute(
            select(UserSkill.user_id, Skill.name)
            .join(Skill, Skill.id == UserSkill.skill_id)
            .where(UserSkill.user_id.in_(alumni_ids))
            .order_by(Skill.name)
        ).all()
        for alumni_id, name in rows:
            skills[alumni_id].append(name)
        return skills

    @staticmethod
    def _mentor_read(
        user: User, profile: AlumniProfile, skills: list[str]
    ) -> MentorRead:
        return MentorRead(
            user_id=user.id,
            full_name=user.full_name,
            department=profile.graduation_program,
            graduation_program=profile.graduation_program,
            graduation_year=profile.graduation_year,
            current_professional_field=profile.current_professional_field,
            job_title=profile.job_title,
            company=profile.company,
            expertise=profile.professional_background or profile.current_professional_field,
            skills=skills,
            bio=profile.bio,
        )

    @staticmethod
    def _guidance_read(guidance: CareerGuidance, author: str) -> GuidanceRead:
        return GuidanceRead(
            id=guidance.id,
            alumni_id=guidance.alumni_id,
            alumni_name=author,
            title=guidance.title,
            content=guidance.content,
            topic=guidance.topic,
            status=guidance.status,
            published_at=guidance.published_at,
            created_at=guidance.created_at,
            updated_at=guidance.updated_at,
        )

    @staticmethod
    def _mentorship_read(
        request: MentorshipRequest, student_name: str, alumni_name: str
    ) -> MentorshipRequestRead:
        return MentorshipRequestRead(
            id=request.id,
            student_id=request.student_id,
            student_name=student_name,
            alumni_id=request.alumni_id,
            alumni_name=alumni_name,
            message=request.message,
            response=request.response,
            status=request.status,
            responded_at=request.responded_at,
            created_at=request.created_at,
            updated_at=request.updated_at,
        )
