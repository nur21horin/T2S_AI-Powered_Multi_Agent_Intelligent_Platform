"""UTC helpers for timezone-aware values persisted by SQLite and PostgreSQL."""
from datetime import UTC, datetime


def as_utc(value: datetime) -> datetime:
    """Return an aware UTC datetime.

    SQLite drops timezone metadata from ``DateTime(timezone=True)`` columns. The
    application normalizes schedule/deadline values to UTC before persistence,
    so a naive value read back from those columns represents UTC.
    """
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def utc_now() -> datetime:
    """Return the current time in UTC without consulting local machine time."""
    return datetime.now(UTC)
