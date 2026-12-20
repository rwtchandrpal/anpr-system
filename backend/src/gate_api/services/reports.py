"""Reports (PRD A-7): counts over a date range, grouped in local time (``LOCAL_TIMEZONE``)."""

from datetime import date, timedelta
from typing import Any

from sqlalchemy import Select, extract, func, select
from sqlalchemy.orm import Session

from gate_api.config import settings
from gate_api.models import Entry, VisitPurpose
from gate_api.timeutil import local_day_bounds


def _local(column):
    """``captured_at`` as a local wall-clock timestamp."""
    return func.timezone(settings.local_timezone, column)


def _in_range(query: Select, date_from: date, date_to: date) -> Select:
    return query.where(
        Entry.captured_at >= local_day_bounds(date_from)[0],
        Entry.captured_at < local_day_bounds(date_to)[1],
    )


def summary(db: Session, date_from: date, date_to: date) -> dict[str, Any]:
    def counts(column) -> dict[str, int]:
        rows = db.execute(
            _in_range(select(column, func.count()).group_by(column), date_from, date_to)
        ).all()
        return {str(key): n for key, n in rows}

    by_type = counts(Entry.entry_type)
    return {
        "from": date_from,
        "to": date_to,
        "total": sum(by_type.values()),
        "by_type": by_type,
        "by_decision": counts(Entry.decision),
        "by_outcome": counts(Entry.outcome),
        "by_source": counts(Entry.source),
    }


def daily(db: Session, date_from: date, date_to: date) -> list[dict[str, Any]]:
    day = func.date(_local(Entry.captured_at)).label("day")
    rows = db.execute(
        _in_range(
            select(day, Entry.entry_type, func.count()).group_by(day, Entry.entry_type),
            date_from,
            date_to,
        ).order_by(day)
    ).all()
    # Every day in the range, so quiet days show as zero instead of being skipped.
    out: dict[date, dict[str, Any]] = {}
    d = date_from
    while d <= date_to:
        out[d] = {"day": d, "registered": 0, "visitor": 0, "unknown": 0}
        d += timedelta(days=1)
    for d, entry_type, n in rows:
        out[d][entry_type] = n
    for row in out.values():
        row["total"] = row["registered"] + row["visitor"] + row["unknown"]
    return list(out.values())


def hourly(db: Session, date_from: date, date_to: date) -> list[dict[str, Any]]:
    """All 24 hours, so busy and quiet hours both show."""
    hour = extract("hour", _local(Entry.captured_at)).label("hour")
    rows = db.execute(
        _in_range(select(hour, func.count()).group_by(hour), date_from, date_to)
    ).all()
    counts = {int(h): n for h, n in rows}
    return [{"hour": h, "count": counts.get(h, 0)} for h in range(24)]


def purposes(db: Session, date_from: date, date_to: date) -> list[dict[str, Any]]:
    """Visitors let in by the guard, per purpose (no purpose: "Not recorded")."""
    label = func.coalesce(VisitPurpose.label, "Not recorded").label("purpose")
    rows = db.execute(
        _in_range(
            select(label, func.count())
            .select_from(Entry)
            .outerjoin(VisitPurpose, VisitPurpose.id == Entry.purpose_id)
            .where(Entry.entry_type == "visitor", Entry.outcome == "allowed")
            .group_by(label),
            date_from,
            date_to,
        ).order_by(func.count().desc())
    ).all()
    return [{"purpose": p, "count": n} for p, n in rows]
