from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import StudentPortfolioRecordType
from app.db.base import Base
from app.db.mixins import TimestampMixin


class StudentPortfolioRecord(TimestampMixin, Base):
    __tablename__ = "student_portfolio_records"
    __table_args__ = (
        CheckConstraint(
            "record_type IN ('ACHIEVEMENT', 'COURSE', 'ACTIVITY', 'CERTIFICATION')",
            name="valid_record_type",
        ),
        UniqueConstraint("user_id", "record_type", "title", name="uq_student_record_user_type_title"),
        Index("ix_student_portfolio_records_user_type", "user_id", "record_type"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    record_type: Mapped[StudentPortfolioRecordType] = mapped_column(
        String(24), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[str | None] = mapped_column(String(80))
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    issuing_organization: Mapped[str | None] = mapped_column(String(160))
    credential_url: Mapped[str | None] = mapped_column(String(2048))
