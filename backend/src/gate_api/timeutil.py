"""Times are stored in UTC; "today" for guards is the local (IST) calendar day."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from gate_api.config import settings


def local_tz() -> ZoneInfo:
    return ZoneInfo(settings.local_timezone)


def now_utc() -> datetime:
    return datetime.now(UTC)


def local_today() -> date:
    return now_utc().astimezone(local_tz()).date()


def local_day_bounds(day: date) -> tuple[datetime, datetime]:
    """Start (inclusive) and end (exclusive) of a local calendar day, in UTC."""
    start = datetime.combine(day, time.min, tzinfo=local_tz())
    return start.astimezone(UTC), (start + timedelta(days=1)).astimezone(UTC)
