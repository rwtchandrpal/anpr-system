from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import FileResponse

from gate_api import security
from gate_api.models import Entry
from gate_api.security import DB, CurrentUser
from gate_api.services import audit, images
from gate_api.timeutil import local_day_bounds, local_today

router = APIRouter(prefix="/entries", tags=["entries"])


def get_visible_entry(db: DB, entry_id: int, user) -> Entry:
    """The entry if this user may see it. Guards see only today's entries (404 otherwise)."""
    entry = db.get(Entry, entry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Entry not found")
    if user.role != "admin":
        start, end = local_day_bounds(local_today())
        if not (start <= entry.captured_at < end):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Entry not found")
    return entry


@router.get("/{entry_id}/crop")
def get_crop(entry_id: int, request: Request, db: DB, user: CurrentUser) -> FileResponse:
    entry = get_visible_entry(db, entry_id, user)
    if not entry.crop_path:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No image for this entry")
    try:
        path = images.resolve(entry.crop_path)
    except ValueError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No image for this entry") from exc
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No image for this entry")
    audit.record(
        db,
        "image.view",
        user_id=user.id,
        entity="entry",
        entity_id=entry.id,
        ip=security.client_ip(request),
    )
    db.commit()
    return FileResponse(
        path, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"}
    )
