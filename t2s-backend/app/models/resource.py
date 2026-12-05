from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, String, Table, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.skill import Skill


resource_skills = Table(
    "resource_skills",
    Base.metadata,
    Column("resource_id", Uuid(as_uuid=True), ForeignKey("learning_resources.id", ondelete="CASCADE"), primary_key=True),
    Column("skill_id", Uuid(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
    Index("ix_resource_skills_skill_id", "skill_id"),
)


class Resource(TimestampMixin, Base):
    __tablename__ = "learning_resources"
    __table_args__ = (
        CheckConstraint(
            "difficulty IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED')",
            name="valid_difficulty",
        ),
        Index("ix_learning_resources_title", "title"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False, unique=True)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    skills: Mapped[list["Skill"]] = relationship(
        secondary=resource_skills,
        back_populates="resources",
    )
