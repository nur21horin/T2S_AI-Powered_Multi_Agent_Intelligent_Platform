from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from uuid import uuid4

import pytest
from pydantic import ValidationError

import app.services.opportunity_service as opportunity_service_module
from app.db.base import Base
from app.models.opportunity import Opportunity
from app.models.user import User
from app.core.enums import OpportunityApplicationStatus, OpportunityStatus, OpportunityType, UserRole
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.schemas.opportunity import OpportunityApplicationCreate, OpportunityApplicationReview, OpportunityCreate, OpportunityUpdate
from app.services.opportunity_service import OpportunityService
from app.utils.datetime import as_utc


def _actor(role=UserRole.STUDENT):
    return SimpleNamespace(id=uuid4(), role=role)


def _opportunity(owner_id, status=OpportunityStatus.DRAFT, deadline=None):
    return SimpleNamespace(
        id=uuid4(), owner_id=owner_id, title="Opportunity", description="Description",
        organization="Alumni Co", opportunity_type=OpportunityType.JOB,
        location=None, application_url=None, deadline=deadline, status=status,
    )


def test_only_alumni_or_admin_can_create_opportunities():
    with pytest.raises(ForbiddenError):
        OpportunityService(Mock()).create(_actor(), OpportunityCreate(title="x", description="y", opportunity_type=OpportunityType.JOB, organization="z"))


def test_update_preserves_omitted_fields():
    actor = _actor(UserRole.ALUMNI)
    opportunity = _opportunity(actor.id)
    db = Mock()
    db.scalar.return_value = opportunity
    OpportunityService(db).update(actor, opportunity.id, OpportunityUpdate(title="Updated"))
    assert opportunity.title == "Updated"
    assert opportunity.description == "Description"
    assert opportunity.organization == "Alumni Co"


def test_publishing_expired_opportunity_is_rejected(monkeypatch):
    actor = _actor(UserRole.ALUMNI)
    opportunity = _opportunity(actor.id, deadline=datetime.now(UTC) - timedelta(minutes=1))
    db = Mock()
    db.scalar.return_value = opportunity
    monkeypatch.setattr(opportunity_service_module, "record_privileged_action", Mock())
    with pytest.raises(ConflictError, match="deadline must be in the future"):
        OpportunityService(db).publish(actor, opportunity.id)
    db.commit.assert_not_called()


def _apply_with_mock_db(deadline, now, monkeypatch):
    monkeypatch.setattr(opportunity_service_module, "utc_now", lambda: now)
    actor = _actor()
    opportunity = _opportunity(_actor(UserRole.ALUMNI).id, OpportunityStatus.PUBLISHED, deadline)
    db = Mock()
    db.scalar.side_effect = [opportunity, None]
    result = OpportunityService(db).apply(actor, opportunity.id, OpportunityApplicationCreate())
    db.commit.assert_called_once()
    return result


def test_future_timezone_aware_opportunity_deadline_allows_application(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    result = _apply_with_mock_db(now + timedelta(seconds=1), now, monkeypatch)
    assert result is not None


def test_future_timezone_naive_utc_opportunity_deadline_allows_application(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    result = _apply_with_mock_db((now + timedelta(seconds=1)).replace(tzinfo=None), now, monkeypatch)
    assert result is not None


def test_past_timezone_aware_opportunity_deadline_is_rejected(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    monkeypatch.setattr(opportunity_service_module, "utc_now", lambda: now)
    actor = _actor()
    opportunity = _opportunity(_actor(UserRole.ALUMNI).id, OpportunityStatus.PUBLISHED, now - timedelta(seconds=1))
    db = Mock()
    db.scalar.return_value = opportunity

    with pytest.raises(ConflictError, match="application deadline has passed"):
        OpportunityService(db).apply(actor, opportunity.id, OpportunityApplicationCreate())
    db.commit.assert_not_called()


def test_past_timezone_naive_utc_opportunity_deadline_is_rejected(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    monkeypatch.setattr(opportunity_service_module, "utc_now", lambda: now)
    actor = _actor()
    opportunity = _opportunity(
        _actor(UserRole.ALUMNI).id, OpportunityStatus.PUBLISHED,
        (now - timedelta(seconds=1)).replace(tzinfo=None),
    )
    db = Mock()
    db.scalar.return_value = opportunity

    with pytest.raises(ConflictError, match="application deadline has passed"):
        OpportunityService(db).apply(actor, opportunity.id, OpportunityApplicationCreate())
    db.commit.assert_not_called()


def test_opportunity_without_deadline_allows_application(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    assert _apply_with_mock_db(None, now, monkeypatch) is not None


def test_deadline_exactly_at_current_time_is_expired(monkeypatch):
    now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    monkeypatch.setattr(opportunity_service_module, "utc_now", lambda: now)
    actor = _actor()
    opportunity = _opportunity(_actor(UserRole.ALUMNI).id, OpportunityStatus.PUBLISHED, now)
    db = Mock()
    db.scalar.return_value = opportunity

    with pytest.raises(ConflictError, match="application deadline has passed"):
        OpportunityService(db).apply(actor, opportunity.id, OpportunityApplicationCreate())
    db.commit.assert_not_called()


@pytest.mark.parametrize(("offset", "should_allow"), [(timedelta(days=1), True), (timedelta(days=-1), False)])
def test_sqlite_timezone_naive_deadlines_follow_utc_convention(offset, should_allow, monkeypatch):
    fixed_now = datetime(2035, 4, 5, 12, tzinfo=UTC)
    monkeypatch.setattr(opportunity_service_module, "utc_now", lambda: fixed_now)
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            owner = User(email=f"owner-{uuid4().hex}@example.com", full_name="Owner", password_hash="unused", role=UserRole.ALUMNI, is_verified=True)
            applicant = User(email=f"applicant-{uuid4().hex}@example.com", full_name="Applicant", password_hash="unused", role=UserRole.STUDENT, is_verified=True)
            db.add_all((owner, applicant))
            db.flush()
            opportunity = Opportunity(
                owner_id=owner.id, title="Opportunity", description="Description",
                opportunity_type=OpportunityType.JOB, organization="Example", status=OpportunityStatus.PUBLISHED,
                deadline=(fixed_now + offset).replace(tzinfo=None),
            )
            db.add(opportunity)
            db.commit()
            opportunity_id = opportunity.id
            db.expire_all()
            loaded = db.get(Opportunity, opportunity_id)
            assert loaded is not None and loaded.deadline is not None
            assert loaded.deadline.tzinfo is None  # SQLite drops timezone metadata.
            if should_allow:
                result = OpportunityService(db).apply(applicant, opportunity_id, OpportunityApplicationCreate())
                assert result.status == OpportunityApplicationStatus.PENDING
            else:
                with pytest.raises(ConflictError, match="application deadline has passed"):
                    OpportunityService(db).apply(applicant, opportunity_id, OpportunityApplicationCreate())
    finally:
        engine.dispose()


def test_opportunity_create_normalizes_offset_to_utc_for_sqlite_and_read_schema(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    client_deadline = datetime(2035, 4, 6, 0, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    expected_utc = client_deadline.astimezone(UTC)
    monkeypatch.setattr(opportunity_service_module, "record_privileged_action", Mock())
    try:
        with Session(engine) as db:
            owner = User(email=f"create-{uuid4().hex}@example.com", full_name="Owner", password_hash="unused", role=UserRole.ALUMNI, is_verified=True)
            db.add(owner)
            db.commit()
            created = OpportunityService(db).create(owner, OpportunityCreate(
                title="Opportunity", description="Description", opportunity_type=OpportunityType.JOB,
                organization="Example", deadline=client_deadline,
            ))
            db.expire_all()
            loaded = db.get(Opportunity, created.id)
            assert loaded is not None and loaded.deadline is not None
            assert loaded.deadline.tzinfo is None
            assert loaded.deadline == expected_utc.replace(tzinfo=None)
            from app.schemas.opportunity import OpportunityRead
            serialized = OpportunityRead.model_validate(loaded)
            assert serialized.deadline == expected_utc
            assert serialized.deadline.tzinfo is UTC
    finally:
        engine.dispose()


def test_postgresql_opportunity_deadline_round_trip_is_utc(test_database_url, migrated_test_database):
    engine = create_engine(test_database_url)
    deadline = datetime(2035, 4, 5, 18, 30, tzinfo=UTC).astimezone(
        timezone(timedelta(hours=5, minutes=30))
    )
    owner = User(email=f"postgres-{uuid4().hex}@example.com", full_name="PG Owner", password_hash="unused", role=UserRole.ALUMNI, is_verified=True)
    opportunity = Opportunity(
        owner_id=owner.id, title="PG Opportunity", description="Description",
        opportunity_type=OpportunityType.JOB, organization="Example", status=OpportunityStatus.PUBLISHED,
        deadline=as_utc(deadline),
    )
    try:
        with Session(engine) as db:
            db.add_all((owner, opportunity))
            db.commit()
            opportunity_id = opportunity.id
            owner_id = owner.id
            db.expire_all()
            loaded = db.get(Opportunity, opportunity_id)
            assert loaded is not None and loaded.deadline is not None
            assert loaded.deadline.tzinfo is not None
            assert as_utc(loaded.deadline) == as_utc(deadline)
    finally:
        with Session(engine) as cleanup:
            persisted = cleanup.get(Opportunity, opportunity.id)
            if persisted is not None:
                cleanup.delete(persisted)
            persisted_owner = cleanup.get(User, owner.id)
            if persisted_owner is not None:
                cleanup.delete(persisted_owner)
            cleanup.commit()
        engine.dispose()


def test_draft_opportunity_is_not_visible_to_other_users():
    actor = _actor()
    opportunity = _opportunity(_actor(UserRole.ALUMNI).id)
    db = Mock()
    db.get.return_value = opportunity
    with pytest.raises(NotFoundError):
        OpportunityService(db).get(actor, opportunity.id)


def test_owner_cannot_apply_to_own_opportunity():
    actor = _actor(UserRole.ALUMNI)
    opportunity = _opportunity(actor.id, OpportunityStatus.PUBLISHED)
    db = Mock()
    db.scalar.return_value = opportunity
    with pytest.raises(ForbiddenError):
        OpportunityService(db).apply(actor, opportunity.id, OpportunityApplicationCreate())


def test_withdrawn_application_can_be_reactivated(monkeypatch):
    actor = _actor()
    opportunity = _opportunity(_actor(UserRole.ALUMNI).id, OpportunityStatus.PUBLISHED)
    application = SimpleNamespace(status=OpportunityApplicationStatus.WITHDRAWN, cover_note="old", reviewed_at=datetime.now(UTC))
    db = Mock()
    db.scalar.side_effect = [opportunity, application]
    monkeypatch.setattr(opportunity_service_module, "record_privileged_action", Mock())
    result = OpportunityService(db).apply(actor, opportunity.id, OpportunityApplicationCreate(cover_note="new"))
    assert result is application
    assert application.status == OpportunityApplicationStatus.PENDING
    assert application.cover_note == "new"
    assert application.reviewed_at is None


def test_application_review_only_accepts_terminal_review_states():
    with pytest.raises(ValidationError):
        OpportunityApplicationReview(status=OpportunityApplicationStatus.PENDING)


def test_owner_can_accept_pending_application(monkeypatch):
    actor = _actor(UserRole.ALUMNI)
    opportunity = _opportunity(actor.id, OpportunityStatus.PUBLISHED)
    application = SimpleNamespace(id=uuid4(), opportunity_id=opportunity.id, applicant_id=uuid4(), status=OpportunityApplicationStatus.PENDING, reviewed_at=None)
    db = Mock()
    db.scalar.side_effect = [application, opportunity, application]
    monkeypatch.setattr(opportunity_service_module, "record_privileged_action", Mock())
    result = OpportunityService(db).review_application(actor, application.id, OpportunityApplicationReview(status=OpportunityApplicationStatus.ACCEPTED))
    assert result is application
    assert application.status == OpportunityApplicationStatus.ACCEPTED
    assert application.reviewed_at is not None


def test_opportunity_deadline_must_be_timezone_aware():
    with pytest.raises(ValidationError):
        OpportunityCreate(title="x", description="y", opportunity_type=OpportunityType.JOB, organization="z", deadline=datetime(2030, 1, 1))
