"""Live updates for open screens: Server-Sent Events and camera status (PRD G-8, G-9)."""

import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from gate_api.schemas.worker import CameraStatus
from gate_api.security import DB, CurrentUser
from gate_api.services import cameras
from gate_api.services.events import bus, format_sse
from gate_api.timeutil import now_utc

router = APIRouter(tags=["events"])

PING_SECONDS = 20.0


@router.get("/events/stream")
async def stream(request: Request, _: CurrentUser) -> StreamingResponse:
    """``entry.created``, ``entry.updated``, ``camera.status`` and a ``ping`` every 20 s.
    After a reconnect the browser should refetch today's entries (nothing is replayed)."""
    queue = bus.subscribe()

    async def events():
        try:
            yield "retry: 3000\n\n"
            while not await request.is_disconnected():
                try:
                    event, data = await asyncio.wait_for(queue.get(), PING_SECONDS)
                except TimeoutError:
                    event, data = "ping", "{}"
                yield format_sse(event, data)
        finally:
            bus.unsubscribe(queue)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get("/cameras")
def list_cameras(db: DB, _: CurrentUser) -> list[CameraStatus]:
    now = now_utc()
    return [CameraStatus.model_validate(s) for s in cameras.all_status(db, now)]
