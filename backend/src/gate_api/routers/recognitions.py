import logging
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Request, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from gate_api.routers.entries import entry_out, publish
from gate_api.routers.errors import read_upload
from gate_api.schemas.entries import EntryOut
from gate_api.security import DB, CurrentUser
from gate_api.services import entries as entry_service
from gate_api.services import recognition
from gate_api.timeutil import local_today, now_utc

log = logging.getLogger(__name__)
router = APIRouter(prefix="/recognitions", tags=["recognitions"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def recognise_photo(
    request: Request, db: DB, user: CurrentUser, photo: Annotated[UploadFile, File()]
) -> EntryOut:
    """Upload one vehicle photo: recognise, decide, save the entry and return it."""
    engine: recognition.Engine = request.app.state.engine
    if not engine.loaded:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Recognition is not available (models not loaded). Check vehicles manually.",
        )
    data = await read_upload(photo)
    try:
        image = recognition.decode_image(data)
    except recognition.BadImage as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc

    captured_at = now_utc()
    reader = engine.reader
    assert reader is not None
    try:
        read = await run_in_threadpool(reader.read_plate, image)
    except Exception:
        log.exception("Recognition failed; saving Check SYSTEM_ERROR")
        entry = entry_service.create_system_error(
            db, source="photo", captured_at=captured_at, model_version=reader.model_version
        )
    else:
        entry = entry_service.create_from_read(
            db,
            read,
            source="photo",
            captured_at=captured_at,
            today=local_today(),
            model_version=reader.model_version,
        )
    db.commit()
    return publish("entry.created", entry_out(db, entry))
