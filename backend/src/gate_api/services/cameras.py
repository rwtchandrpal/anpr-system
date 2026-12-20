"""Camera heartbeats and online/offline status (PRD G-9, architecture §13)."""

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from gate_api.config import settings
from gate_api.models import Camera


def is_online(camera: Camera, now: datetime) -> bool:
    if camera.last_heartbeat_at is None:
        return False
    return now - camera.last_heartbeat_at <= timedelta(seconds=settings.camera_offline_seconds)


def status(camera: Camera, now: datetime) -> dict:
    return {
        "camera_id": camera.id,
        "name": camera.name,
        "online": is_online(camera, now),
        "fps": camera.fps,
        "queue_size": camera.queue_size,
        "last_heartbeat_at": camera.last_heartbeat_at,
    }


def heartbeat(
    db: Session,
    *,
    camera_id: int,
    name: str | None,
    fps: float | None,
    queue_size: int | None,
    worker_run_id: str | None,
    now: datetime,
) -> tuple[Camera, bool]:
    """Record a heartbeat. Returns the camera and whether it just came (back) online."""
    camera = db.get(Camera, camera_id)
    if camera is None:
        camera = Camera(id=camera_id, name=name or f"camera-{camera_id}")
        db.add(camera)
        was_online = False
    else:
        was_online = is_online(camera, now)
    if name:
        camera.name = name
    camera.last_heartbeat_at = now
    camera.fps = fps
    camera.queue_size = queue_size
    camera.worker_run_id = worker_run_id
    db.flush()
    return camera, not was_online


def all_status(db: Session, now: datetime) -> list[dict]:
    return [status(c, now) for c in db.scalars(select(Camera).order_by(Camera.id))]
