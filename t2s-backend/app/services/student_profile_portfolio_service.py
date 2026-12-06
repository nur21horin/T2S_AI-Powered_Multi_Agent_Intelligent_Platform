from datetime import UTC, date, datetime, time
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import StudentPortfolioRecordType, UserRole
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.models.profile import StudentExperience, StudentProfile, StudentPublication
from app.models.student_record import StudentPortfolioRecord
from app.models.user import User
from app.schemas.profile import (
    ProfileExperienceCreate,
    ProfileExperienceUpdate,
    ProfilePortfolioRecordCreate,
    ProfilePortfolioRecordUpdate,
    ProfilePublicationCreate,
    ProfilePublicationUpdate,
)


class StudentProfilePortfolioService:
    """Owner-scoped CRUD for student profile sections."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _profile(self, user: User) -> StudentProfile:
        if user.role != UserRole.STUDENT:
            raise ForbiddenError("Only student accounts have these profile sections.")
        profile = self.db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
        if profile is None:
            raise NotFoundError("Profile has not been created.")
        return profile

    def list_experiences(self, user: User) -> list[StudentExperience]:
        profile = self._profile(user)
        return list(self.db.scalars(
            select(StudentExperience).where(StudentExperience.profile_id == profile.id)
            .order_by(StudentExperience.start_date.desc(), StudentExperience.id)
        ))

    def create_experience(self, user: User, data: ProfileExperienceCreate) -> StudentExperience:
        profile = self._profile(user)
        item = StudentExperience(
            profile_id=profile.id,
            **{key: value.strip() if isinstance(value, str) else value
               for key, value in data.model_dump().items()},
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def update_experience(
        self, user: User, item_id: UUID, data: ProfileExperienceUpdate
    ) -> StudentExperience:
        profile = self._profile(user)
        item = self.db.scalar(select(StudentExperience).where(
            StudentExperience.id == item_id, StudentExperience.profile_id == profile.id,
        ))
        if item is None:
            raise NotFoundError("Experience not found.")
        values = data.model_dump(exclude_unset=True)
        start = values.get("start_date", item.start_date)
        end = values.get("end_date", item.end_date)
        if end is not None and end < start:
            raise BadRequestError("End date must be on or after start date.")
        for key, value in values.items():
            setattr(item, key, value.strip() if isinstance(value, str) else value)
        self.db.commit()
        self.db.refresh(item)
        return item

    def delete_experience(self, user: User, item_id: UUID) -> None:
        profile = self._profile(user)
        item = self.db.scalar(select(StudentExperience).where(
            StudentExperience.id == item_id, StudentExperience.profile_id == profile.id,
        ))
        if item is None:
            raise NotFoundError("Experience not found.")
        self.db.delete(item)
        self.db.commit()

    def list_publications(self, user: User) -> list[StudentPublication]:
        profile = self._profile(user)
        return list(self.db.scalars(
            select(StudentPublication).where(StudentPublication.profile_id == profile.id)
            .order_by(StudentPublication.published_at.desc(), StudentPublication.id)
        ))

    def create_publication(self, user: User, data: ProfilePublicationCreate) -> StudentPublication:
        profile = self._profile(user)
        values = data.model_dump()
        values["title"] = values["title"].strip()
        values["url"] = str(values["url"]) if values["url"] else None
        item = StudentPublication(profile_id=profile.id, **values)
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("A publication with this DOI already exists.") from None
        self.db.refresh(item)
        return item

    def update_publication(
        self, user: User, item_id: UUID, data: ProfilePublicationUpdate
    ) -> StudentPublication:
        profile = self._profile(user)
        item = self.db.scalar(select(StudentPublication).where(
            StudentPublication.id == item_id, StudentPublication.profile_id == profile.id,
        ))
        if item is None:
            raise NotFoundError("Publication not found.")
        values = data.model_dump(exclude_unset=True)
        for key, value in values.items():
            if key == "url" and value is not None:
                value = str(value)
            if isinstance(value, str):
                value = value.strip()
            setattr(item, key, value)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("A publication with this DOI already exists.") from None
        self.db.refresh(item)
        return item

    def delete_publication(self, user: User, item_id: UUID) -> None:
        profile = self._profile(user)
        item = self.db.scalar(select(StudentPublication).where(
            StudentPublication.id == item_id, StudentPublication.profile_id == profile.id,
        ))
        if item is None:
            raise NotFoundError("Publication not found.")
        self.db.delete(item)
        self.db.commit()

    def list_records(self, user: User) -> list[StudentPortfolioRecord]:
        self._profile(user)
        return list(self.db.scalars(
            select(StudentPortfolioRecord).where(
                StudentPortfolioRecord.user_id == user.id,
                StudentPortfolioRecord.record_type.in_((
                    StudentPortfolioRecordType.ACHIEVEMENT,
                    StudentPortfolioRecordType.CERTIFICATION,
                )),
            ).order_by(StudentPortfolioRecord.occurred_at.desc(), StudentPortfolioRecord.id)
        ))

    def create_record(self, user: User, data: ProfilePortfolioRecordCreate) -> StudentPortfolioRecord:
        self._profile(user)
        values = data.model_dump()
        values["title"] = values["title"].strip()
        values["record_type"] = StudentPortfolioRecordType(values["record_type"])
        values["credential_url"] = str(values["credential_url"]) if values["credential_url"] else None
        values["occurred_at"] = self._as_datetime(values["occurred_at"])
        item = StudentPortfolioRecord(user_id=user.id, **values)
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("A record with this title already exists.") from None
        self.db.refresh(item)
        return item

    def update_record(
        self, user: User, item_id: UUID, data: ProfilePortfolioRecordUpdate
    ) -> StudentPortfolioRecord:
        self._profile(user)
        item = self.db.scalar(select(StudentPortfolioRecord).where(
            StudentPortfolioRecord.id == item_id,
            StudentPortfolioRecord.user_id == user.id,
            StudentPortfolioRecord.record_type.in_((
                StudentPortfolioRecordType.ACHIEVEMENT,
                StudentPortfolioRecordType.CERTIFICATION,
            )),
        ))
        if item is None:
            raise NotFoundError("Portfolio record not found.")
        values = data.model_dump(exclude_unset=True)
        for key, value in values.items():
            if key == "credential_url" and value is not None:
                value = str(value)
            if key == "occurred_at":
                value = self._as_datetime(value)
            if isinstance(value, str):
                value = value.strip()
            setattr(item, key, value)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("A record with this title already exists.") from None
        self.db.refresh(item)
        return item

    def delete_record(self, user: User, item_id: UUID) -> None:
        self._profile(user)
        item = self.db.scalar(select(StudentPortfolioRecord).where(
            StudentPortfolioRecord.id == item_id,
            StudentPortfolioRecord.user_id == user.id,
            StudentPortfolioRecord.record_type.in_((
                StudentPortfolioRecordType.ACHIEVEMENT,
                StudentPortfolioRecordType.CERTIFICATION,
            )),
        ))
        if item is None:
            raise NotFoundError("Portfolio record not found.")
        self.db.delete(item)
        self.db.commit()

    @staticmethod
    def _as_datetime(value: date | datetime | None) -> datetime | None:
        if isinstance(value, date) and not isinstance(value, datetime):
            return datetime.combine(value, time.min, tzinfo=UTC)
        return value