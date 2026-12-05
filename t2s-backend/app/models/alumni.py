from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import CareerGuidanceStatus, CareerGuidanceTopic, MentorshipStatus
from app.db.base import Base
from app.db.mixins import TimestampMixin


class CareerGuidance(TimestampMixin, Base):
    __tablename__ = "career_guidance"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="title_nonempty"),
        CheckConstraint("length(trim(content)) > 0", name="content_nonempty"),
        Index("ix_career_guidance_status_topic", "status", "topic"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    alumni_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[CareerGuidanceTopic] = mapped_column(
        SAEnum(
            CareerGuidanceTopic,
            name="career_guidance_topic",
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
        ),
        nullable=False,
    )
    status: Mapped[CareerGuidanceStatus] = mapped_column(
        SAEnum(
            CareerGuidanceStatus,
            name="career_guidance_status",
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
        ),
        nullable=False,
        default=CareerGuidanceStatus.DRAFT,
        server_default=CareerGuidanceStatus.DRAFT.value,
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MentorshipRequest(TimestampMixin, Base):
    __tablename__ = "mentorship_requests"
    __table_args__ = (
        CheckConstraint("length(trim(message)) > 0", name="message_nonempty"),
        Index(
            "ix_mentorship_requests_alumni_status",
            "alumni_id",
            "status",
            "created_at",
        ),
        Index(
            "ix_mentorship_requests_pending_pair",
            "student_id",
            "alumni_id",
            unique=True,
            sqlite_where=text("status = 'PENDING'"),
            postgresql_where=text("status = 'PENDING'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    student_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    alumni_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    response: Mapped[str | None] = mapped_column(Text)
    status: Mapped[MentorshipStatus] = mapped_column(
        SAEnum(
            MentorshipStatus,
            name="mentorship_status",
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
        ),
        nullable=False,
        default=MentorshipStatus.PENDING,
        server_default=MentorshipStatus.PENDING.value,
    )
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
