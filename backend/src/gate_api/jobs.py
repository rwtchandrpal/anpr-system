"""Periodic background jobs run inside the API process (started in ``main.lifespan``).

- Camera status: every 5 s, publish ``camera.status`` when a camera goes offline
  (no heartbeat for CAMERA_OFFLINE_SECONDS) or comes back (PRD G-9).
- Unresolved Checks: every 60 s, pending Checks older than ``unresolved_after_minutes``
  become ``unresolved`` (PRD G-5).
- Image retention: every 6 h, images older than ``image_retention_days`` are deleted
  (ADM-14).

Each run uses its own DB session in a worker thread; an error is logged and the job goes on.
"""

import asyncio
import logging

from fastapi.concurrency import run_in_threadpool

from gate_api import db as database
from gate_api.routers.entries import entry_out
from gate_api.services import cameras, retention
from gate_api.services import entries as entry_service
from gate_api.services.events import bus
from gate_api.services.settings import get_setting
from gate_api.timeutil import now_utc

log = logging.getLogger(__name__)


class CameraWatch:
    def __init__(self) -> None:
        self.online: dict[int, bool] = {}

    def run_once(self) -> list[dict]:
        """Publish status changes since the last run. Returns the changes."""
        with database.session_factory()() as db:
            statuses = cameras.all_status(db, now_utc())
        changes = [s for s in statuses if self.online.get(s["camera_id"]) != s["online"]]
        for s in statuses:
            self.online[s["camera_id"]] = s["online"]
        for change in changes:
            bus.publish("camera.status", change)
        return changes


def mark_unresolved_once() -> int:
    with database.session_factory()() as db:
        minutes = int(get_setting(db, "unresolved_after_minutes"))
        changed = entry_service.mark_unresolved(db, now=now_utc(), after_minutes=minutes)
        db.commit()
        for entry in changed:
            bus.publish("entry.updated", entry_out(db, entry).model_dump(mode="json"))
        return len(changed)


def retention_once() -> int:
    with database.session_factory()() as db:
        days = int(get_setting(db, "image_retention_days"))
        result = retention.run(db, now=now_utc(), days=days)
        db.commit()
        if result.entries:
            log.info("Retention: cleared images of %d entries", result.entries)
        return result.entries


async def _every(seconds: float, func) -> None:
    while True:
        try:
            await run_in_threadpool(func)
        except Exception:
            log.exception("Background job %s failed", getattr(func, "__name__", func))
        await asyncio.sleep(seconds)


def start() -> list[asyncio.Task]:
    watch = CameraWatch()
    return [
        asyncio.create_task(_every(5, watch.run_once)),
        asyncio.create_task(_every(60, mark_unresolved_once)),
        asyncio.create_task(_every(6 * 3600, retention_once)),
    ]
