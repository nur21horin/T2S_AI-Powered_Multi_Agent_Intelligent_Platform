from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

import app.services.team_service as team_service_module
from app.core.enums import InvitationStatus
from app.core.exceptions import ConflictError
from app.services.team_service import TeamService


def _invitation(expiration):
    return SimpleNamespace(
        id=uuid4(), team_id=uuid4(), invitee_id=uuid4(), status=InvitationStatus.PENDING,
        expires_at=expiration, responded_at=None,
    )


def test_team_invitation_accepts_future_sqlite_naive_expiration(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    monkeypatch.setattr(team_service_module, "utc_now", lambda: now)
    actor = SimpleNamespace(id=uuid4())
    invitation = _invitation((now + timedelta(seconds=1)).replace(tzinfo=None))
    invitation.invitee_id = actor.id
    db = Mock()
    db.scalar.return_value = invitation

    result = TeamService(db).respond_invitation(actor, invitation.id, accept=False)

    assert result.status == InvitationStatus.REJECTED
    assert invitation.responded_at == now


def test_team_invitation_rejects_expired_sqlite_naive_expiration(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    monkeypatch.setattr(team_service_module, "utc_now", lambda: now)
    actor = SimpleNamespace(id=uuid4())
    invitation = _invitation((now - timedelta(seconds=1)).replace(tzinfo=None))
    invitation.invitee_id = actor.id
    db = Mock()
    db.scalar.return_value = invitation

    with pytest.raises(ConflictError, match="Invitation has expired"):
        TeamService(db).respond_invitation(actor, invitation.id, accept=True)
    assert invitation.status == InvitationStatus.EXPIRED
