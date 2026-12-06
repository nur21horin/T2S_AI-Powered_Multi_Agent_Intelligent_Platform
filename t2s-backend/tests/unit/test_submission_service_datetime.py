from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

import app.services.submission_service as submission_service_module
from app.core.enums import TaskStatus
from app.core.exceptions import ConflictError
from app.services.submission_service import SubmissionService


def _service_with_task(monkeypatch, *, starts_at, due_at, now):
    monkeypatch.setattr(submission_service_module, "utc_now", lambda: now)
    actor = SimpleNamespace(id=uuid4())
    room = SimpleNamespace(id=uuid4(), is_archived=False)
    task = SimpleNamespace(id=uuid4(), room_id=room.id, status=TaskStatus.PUBLISHED,
                           starts_at=starts_at, due_at=due_at)
    db = Mock()
    db.get.side_effect = [task, room]
    db.scalar.return_value = object()
    return SubmissionService(db), actor, task


def test_task_submission_window_accepts_sqlite_naive_utc_schedule(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    service, actor, task = _service_with_task(
        monkeypatch, starts_at=(now - timedelta(hours=1)).replace(tzinfo=None),
        due_at=(now + timedelta(hours=1)).replace(tzinfo=None), now=now,
    )
    assert service._eligible_task(actor, task.id) is task


def test_task_submission_window_rejects_expired_sqlite_naive_deadline(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    service, actor, task = _service_with_task(
        monkeypatch, starts_at=None,
        due_at=(now - timedelta(seconds=1)).replace(tzinfo=None), now=now,
    )
    with pytest.raises(ConflictError, match="submission deadline has passed"):
        service._eligible_task(actor, task.id)
