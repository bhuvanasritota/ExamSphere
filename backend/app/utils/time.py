"""
PostgreSQL (the production target) round-trips timezone-aware datetimes
correctly. SQLite (used for fast local unit tests) silently stores and
returns naive datetimes even for `DateTime(timezone=True)` columns. This
helper normalizes any datetime read back from the DB to be UTC-aware before
it's compared against `datetime.now(timezone.utc)`, so the same comparison
code works correctly on both backends.
"""
from datetime import datetime, timezone


def to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
