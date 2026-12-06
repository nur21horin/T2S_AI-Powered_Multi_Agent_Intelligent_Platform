"""Durable reminder delivery through the existing in-app notification inbox."""
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.enums import NotificationType
from app.models.student_reminder import StudentReminder
from app.services.notification_service import NotificationService
from app.utils.datetime import as_utc


def deliver_due_student_reminders(db: Session, *, now: datetime | None = None, limit: int = 100) -> int:
    """Atomically turn due pending reminders into one in-app notification each.

    Status update and notification insert share a transaction, so concurrent
    scheduler workers or a process restart cannot duplicate delivery.
    """
    current = as_utc(now or datetime.now(UTC))
    reminder_ids = list(db.scalars(
        select(StudentReminder.id)
        .where(StudentReminder.status == "PENDING", StudentReminder.remind_at <= current)
        .order_by(StudentReminder.remind_at, StudentReminder.id)
        .limit(limit)
    ))
    delivered = 0
    for reminder_id in reminder_ids:
        reminder = db.execute(
            update(StudentReminder)
            .where(
                StudentReminder.id == reminder_id,
                StudentReminder.status == "PENDING",
                StudentReminder.remind_at <= current,
            )
            .values(status="DELIVERED", delivered_at=current)
            .returning(StudentReminder.id, StudentReminder.user_id, StudentReminder.title)
        ).one_or_none()
        if reminder is None:
            continue
        _, user_id, title = reminder
        NotificationService(db).create(
            recipient_id=user_id,
            notification_type=NotificationType.STUDENT_REMINDER,
            title=title,
            body="Your study reminder is due.",
        )
        db.commit()
        delivered += 1
    return delivered
