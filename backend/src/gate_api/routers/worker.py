"""Routes for the inference worker (architecture §5.2). Bearer WORKER_TOKEN only."""

import json
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError

from gate_api.models import Camera
from gate_api.routers.entries import entry_out
from gate_api.routers.errors import read_upload
from gate_api.schemas.worker import Heartbeat, WorkerEntryOut, WorkerRead
from gate_api.security import DB, WorkerAuth
from gate_api.services import cameras
from gate_api.services import entries as entry_service
from gate_api.services.events import bus
from gate_api.services.settings import get_setting
from gate_api.timeutil import local_today, now_utc

router = APIRouter(prefix="/worker", tags=["worker"], dependencies=[WorkerAuth])

_JPEG = b"\xff\xd8\xff"


@router.post("/entries")
async def post_entry(
    response: Response,
    db: DB,
    read: Annotated[str, Form(description="WorkerRead as JSON")],
    crop: Annotated[UploadFile | None, File()] = None,
) -> WorkerEntryOut:
    """Save one vehicle read. Safe to retry: the same ``track_key`` never makes a second
    entry, and the same plate within the duplicate window returns the existing entry."""
    try:
        data = WorkerRead.model_validate(json.loads(read))
    except (ValueError, ValidationError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Invalid read") from exc
    crop_jpeg = await read_upload(crop, max_mb=2) if crop is not None else None
    if crop_jpeg is not None and not crop_jpeg.startswith(_JPEG):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Crop must be a JPEG")

    created, out = await run_in_threadpool(_save, db, data, crop_jpeg)
    if created:
        bus.publish("entry.created", out.model_dump(mode="json"))
        response.status_code = status.HTTP_201_CREATED
    return WorkerEntryOut(created=created, entry=out)


def _save(db, data: WorkerRead, crop_jpeg: bytes | None):
    # The camera row must exist for the foreign key; a heartbeat normally creates it first.
    if db.get(Camera, data.camera_id) is None:
        db.add(Camera(id=data.camera_id, name=f"camera-{data.camera_id}"))
        db.flush()
    entry, created = entry_service.create_from_worker(
        db,
        data.model_dump(),
        crop_jpeg,
        today=local_today(),
        window_seconds=int(get_setting(db, "duplicate_window_seconds")),
    )
    db.commit()
    return created, entry_out(db, entry)


@router.post("/heartbeat", status_code=status.HTTP_204_NO_CONTENT)
def heartbeat(body: Heartbeat, db: DB) -> None:
    now = now_utc()
    camera, came_online = cameras.heartbeat(db, **body.model_dump(), now=now)
    db.commit()
    if came_online:
        bus.publish("camera.status", cameras.status(camera, now))
