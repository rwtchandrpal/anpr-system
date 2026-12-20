"""Image retention (architecture §10, ADM-14): delete crop and context images older than
``image_retention_days`` and clear their paths. The entry text stays."""

import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from gate_api.config import settings
from gate_api.models import Entry
from gate_api.services import audit, images

log = logging.getLogger(__name__)

BATCH = 500
LOW_DISK_BYTES = 2 * 1024**3
LOW_DISK_FRACTION = 0.05


@dataclass
class RetentionResult:
    entries: int
    files_deleted: int
    missing: int


def run(db: Session, *, now: datetime, days: int) -> RetentionResult:
    """Delete images of entries captured more than ``days`` days ago. The caller commits."""
    cutoff = now - timedelta(days=days)
    entries = files = missing = 0
    while True:
        batch = db.scalars(
            select(Entry)
            .where(
                Entry.captured_at < cutoff,
                or_(Entry.crop_path.is_not(None), Entry.context_path.is_not(None)),
            )
            .limit(BATCH)
        ).all()
        if not batch:
            break
        for entry in batch:
            for attr in ("crop_path", "context_path"):
                rel = getattr(entry, attr)
                if not rel:
                    continue
                try:
                    path = images.resolve(rel)
                    if path.is_file():
                        path.unlink()
                        files += 1
                    else:
                        missing += 1
                except (OSError, ValueError):
                    log.exception("Could not delete image %s", rel)
                    missing += 1
                setattr(entry, attr, None)
            entries += 1
        db.flush()
    if entries:
        audit.record(
            db,
            "retention.run",
            after={"days": days, "entries": entries, "files_deleted": files, "missing": missing},
        )
    return RetentionResult(entries, files, missing)


def disk_status(path: str | None = None) -> dict:
    """Free space where images are stored; ``low`` below 2 GB or 5 %."""
    target = Path(path or settings.media_dir)
    while not target.exists() and target != target.parent:
        target = target.parent
    try:
        usage = shutil.disk_usage(target)
    except OSError:
        return {"free_gb": None, "low": True}
    low = usage.free < LOW_DISK_BYTES or usage.free < usage.total * LOW_DISK_FRACTION
    return {"free_gb": round(usage.free / 1024**3, 1), "low": low}
