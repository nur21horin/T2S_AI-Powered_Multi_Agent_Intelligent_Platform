from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class StudentProfile(TimestampMixin, Base):
    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint("cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 4)", name="cgpa_range"),
    )
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    department: Mapped[str | None] = mapped_column(String(120))
    headline: Mapped[str | None] = mapped_column(String(180))
    university: Mapped[str | None] = mapped_column(String(180))
    location: Mapped[str | None] = mapped_column(String(120))
    profile_picture_url: Mapped[str | None] = mapped_column(String(2048))
    cover_image_url: Mapped[str | None] = mapped_column(String(2048))
    degree: Mapped[str | None] = mapped_column(String(120))
    major: Mapped[str | None] = mapped_column(String(120))
    start_year: Mapped[int | None] = mapped_column()
    academic_year: Mapped[int | None] = mapped_column()
    semester: Mapped[str | None] = mapped_column(String(60))
    graduation_year: Mapped[int | None] = mapped_column()
    cgpa: Mapped[float | None] = mapped_column(Numeric(4, 2))
    career_goals: Mapped[str | None] = mapped_column(Text)
    orcid_url: Mapped[str | None] = mapped_column(String(2048))
    google_scholar_url: Mapped[str | None] = mapped_column(String(2048))
    leaderboard_visible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    profile_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    education_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    cgpa_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    skills_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    experience_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    projects_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    publications_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    records_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    technical_background: Mapped[str | None] = mapped_column(Text)
    bio: Mapped[str | None] = mapped_column(Text)
    learning_goals: Mapped[str | None] = mapped_column(Text)
    skills_discoverable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    user: Mapped["User"] = relationship("User", back_populates="student_profile")
    experiences: Mapped[list["StudentExperience"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan",
        order_by="StudentExperience.start_date.desc()",
    )
    publications: Mapped[list["StudentPublication"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan",
        order_by="StudentPublication.published_at.desc()",
    )


class StudentExperience(TimestampMixin, Base):
    __tablename__ = "student_experiences"
    __table_args__ = (
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="experience_date_order"),
        Index("ix_student_experiences_profile_dates", "profile_id", "start_date"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    profile_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False
    )
    experience_type: Mapped[str] = mapped_column(String(32), nullable=False)
    organization: Mapped[str] = mapped_column(String(160), nullable=False)
    position: Mapped[str] = mapped_column(String(160), nullable=False)
    employment_type: Mapped[str] = mapped_column(String(32), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)
    profile: Mapped[StudentProfile] = relationship(back_populates="experiences")


class StudentPublication(TimestampMixin, Base):
    __tablename__ = "student_publications"
    __table_args__ = (
        UniqueConstraint("profile_id", "doi", name="uq_student_publications_profile_doi"),
        Index("ix_student_publications_profile_date", "profile_id", "published_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    profile_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    research_project: Mapped[str | None] = mapped_column(String(240))
    doi: Mapped[str | None] = mapped_column(String(180))
    venue: Mapped[str | None] = mapped_column(String(200))
    published_at: Mapped[date | None] = mapped_column(Date)
    url: Mapped[str | None] = mapped_column(String(2048))
    profile: Mapped[StudentProfile] = relationship(back_populates="publications")


class TeacherProfile(TimestampMixin, Base):
    __tablename__ = "teacher_profiles"
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    department: Mapped[str | None] = mapped_column(String(120))
    designation: Mapped[str | None] = mapped_column(String(120))
    introduction: Mapped[str | None] = mapped_column(Text)
    areas_of_expertise: Mapped[str | None] = mapped_column(Text)
    research_interests: Mapped[str | None] = mapped_column(Text)
    mentorship_interests: Mapped[str | None] = mapped_column(Text)
    user: Mapped["User"] = relationship("User", back_populates="teacher_profile")


class AlumniProfile(TimestampMixin, Base):
    __tablename__ = "alumni_profiles"
    __table_args__ = (
        CheckConstraint(
            "experience_years IS NULL OR (experience_years >= 0 AND experience_years <= 80)",
            name="experience_years_range",
        ),
    )
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    graduation_year: Mapped[int | None] = mapped_column()
    graduation_program: Mapped[str | None] = mapped_column(String(120))
    professional_background: Mapped[str | None] = mapped_column(Text)
    current_professional_field: Mapped[str | None] = mapped_column(String(120))
    job_title: Mapped[str | None] = mapped_column(String(120))
    company: Mapped[str | None] = mapped_column(String(160))
    experience_years: Mapped[int | None] = mapped_column()
    linkedin_url: Mapped[str | None] = mapped_column(String(2048))
    github_url: Mapped[str | None] = mapped_column(String(2048))
    bio: Mapped[str | None] = mapped_column(Text)
    mentorship_available: Mapped[bool] = mapped_column(nullable=False, default=False, server_default="false")
    user: Mapped["User"] = relationship("User", back_populates="alumni_profile")
