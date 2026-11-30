from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.enums import AuthTokenPurpose, UserRole
from app.db.base import Base
from app.models import AuthToken, User
from app.repositories.token_repository import TokenRepository


def test_refresh_consumption_works_with_sqlite_timezone_naive_reads():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)

    with Session(engine) as db:
        user = User(
            email=f"refresh-{uuid4().hex}@example.com",
            full_name="Refresh Test",
            password_hash="not-used",
            role=UserRole.STUDENT,
            is_verified=True,
        )
        token = AuthToken(
            user=user,
            token_hash=uuid4().hex,
            purpose=AuthTokenPurpose.REFRESH,
            family_id=uuid4(),
            expires_at=now + timedelta(days=1),
        )
        db.add(token)
        db.commit()

        stored = db.scalar(select(AuthToken).where(AuthToken.id == token.id))
        assert stored is not None
        assert stored.expires_at.tzinfo is None
        assert TokenRepository().consume_refresh(db, token.id, now) is True
        db.expire(stored, ["consumed_at"])
        assert stored.consumed_at is not None

    engine.dispose()
