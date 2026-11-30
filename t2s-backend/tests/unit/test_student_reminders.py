from datetime import UTC, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.core.enums import NotificationType, UserRole
from app.db.base import Base
from app.models.ai_conversation import AIConversation, AIConversationMessage
from app.models.notification import Notification
from app.models.student_reminder import StudentReminder
from app.models.user import User
from app.services.ai_tools_service import AIToolsService
from app.services.student_reminder_service import deliver_due_student_reminders


def _user():
    return User(
        id=uuid4(), email=f"student-{uuid4().hex}@example.test", full_name="Study Student",
        password_hash="unused", role=UserRole.STUDENT, is_verified=True,
    )


def test_reminder_is_persisted_for_authenticated_student():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            student = _user()
            db.add(student)
            db.commit()
            result = AIToolsService(db, student).create_learning_reminder({
                "title": "Review algorithms",
                "remind_at": (datetime.now(ZoneInfo("Asia/Dhaka")) + timedelta(days=1)).isoformat(),
                "timezone": "Asia/Dhaka",
            })
            assert result["success"] is True
            reminder = db.scalar(select(StudentReminder).where(StudentReminder.user_id == student.id))
            assert reminder is not None
            assert reminder.status == "PENDING"
            assert reminder.timezone == "Asia/Dhaka"
    finally:
        engine.dispose()


def test_due_reminder_delivers_one_persistent_in_app_notification():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            student = _user()
            now = datetime(2035, 4, 5, 12, tzinfo=UTC)
            reminder = StudentReminder(
                user_id=student.id, title="Review algorithms", remind_at=now - timedelta(minutes=1),
                timezone="Asia/Dhaka", status="PENDING",
            )
            db.add_all((student, reminder))
            db.commit()
            assert deliver_due_student_reminders(db, now=now) == 1
            assert deliver_due_student_reminders(db, now=now) == 0
            saved = db.get(StudentReminder, reminder.id)
            assert saved is not None and saved.status == "DELIVERED"
            assert db.scalar(select(func.count(Notification.id)).where(
                Notification.recipient_id == student.id,
                Notification.notification_type == NotificationType.STUDENT_REMINDER,
            )) == 1
    finally:
        engine.dispose()


def test_conversation_history_is_scoped_by_owner_and_persistable():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            student = _user()
            other = _user()
            conversation = AIConversation(user_id=student.id)
            db.add_all((student, other, conversation))
            db.flush()
            db.add(AIConversationMessage(
                conversation_id=conversation.id, role="user", content="I know Python."
            ))
            db.commit()
            owned = db.scalar(select(AIConversation).where(
                AIConversation.id == conversation.id, AIConversation.user_id == student.id
            ))
            foreign = db.scalar(select(AIConversation).where(
                AIConversation.id == conversation.id, AIConversation.user_id == other.id
            ))
            assert owned is not None and foreign is None
            history = list(db.scalars(select(AIConversationMessage).where(
                AIConversationMessage.conversation_id == conversation.id
            )))
            assert [message.content for message in history] == ["I know Python."]
    finally:
        engine.dispose()
