"""Worker → API client with an in-memory offline queue (VID-10).

``submit`` never blocks the video loop: reads go into a queue that a sender thread posts in
order. If the API is down, the sender retries with backoff (up to 30 s) and nothing is lost
until the queue is full; then the oldest read is dropped and logged. A read the API rejects
as invalid (4xx other than 401/408/429) is dropped, because retrying cannot help.
"""

import json
import logging
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Any

import httpx

log = logging.getLogger(__name__)

RETRY_STATUSES = {401, 408, 429}
"""4xx answers worth retrying: 401 may be a token being rotated."""


@dataclass
class Pending:
    read: dict[str, Any]
    crop_jpeg: bytes | None
    attempts: int = 0


class ApiClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        queue_max: int = 500,
        transport: httpx.BaseTransport | None = None,
        max_backoff: float = 30.0,
    ):
        self.http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=httpx.Timeout(10.0, connect=3.0),
            transport=transport,
        )
        self.queue: deque[Pending] = deque()
        self.queue_max = queue_max
        self.max_backoff = max_backoff
        self.sent = 0
        self.dropped = 0
        self._cond = threading.Condition()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="api-sender", daemon=True)

    # --- public -------------------------------------------------------------------------
    def start(self) -> "ApiClient":
        self._thread.start()
        return self

    def submit(self, read: dict[str, Any], crop_jpeg: bytes | None) -> None:
        with self._cond:
            if len(self.queue) >= self.queue_max:
                old = self.queue.popleft()
                self.dropped += 1
                log.error("Offline queue full; dropped read %s", old.read.get("track_key"))
            self.queue.append(Pending(read, crop_jpeg))
            self._cond.notify()

    def heartbeat(self, body: dict[str, Any]) -> bool:
        try:
            return self.http.post("/api/worker/heartbeat", json=body).status_code == 204
        except httpx.HTTPError as exc:
            log.warning("Heartbeat failed: %s", exc)
            return False

    def drain(self, timeout: float) -> bool:
        """Wait until the queue is empty (end of a video). Returns True if it emptied."""
        deadline = time.monotonic() + timeout
        with self._cond:
            while self.queue and time.monotonic() < deadline:
                self._cond.wait(0.1)
            return not self.queue

    def stop(self) -> None:
        self._stop.set()
        with self._cond:
            self._cond.notify_all()
        self._thread.join(timeout=5)
        self.http.close()

    # --- sending ------------------------------------------------------------------------
    def post_once(self, item: Pending) -> str:
        """Send one read. Returns ``sent``, ``drop`` or ``retry``."""
        files = {"crop": ("crop.jpg", item.crop_jpeg, "image/jpeg")} if item.crop_jpeg else None
        try:
            res = self.http.post(
                "/api/worker/entries", data={"read": json.dumps(item.read)}, files=files
            )
        except httpx.HTTPError as exc:
            log.warning("API unreachable (%s); will retry", exc.__class__.__name__)
            return "retry"
        except Exception:  # never let the sender thread die: the queue would stall
            log.exception("Unexpected error posting a read; will retry")
            return "retry"
        if res.status_code in (200, 201):
            return "sent"
        if 400 <= res.status_code < 500 and res.status_code not in RETRY_STATUSES:
            log.error("API rejected read %s: %s", item.read.get("track_key"), res.text[:200])
            return "drop"
        log.warning("API answered %s; will retry", res.status_code)
        return "retry"

    def _run(self) -> None:
        backoff = 0.5
        while not self._stop.is_set():
            with self._cond:
                while not self.queue and not self._stop.is_set():
                    self._cond.wait(0.5)
                if self._stop.is_set():
                    return
                item = self.queue[0]
            result = self.post_once(item)
            with self._cond:
                if result == "retry":
                    item.attempts += 1
                else:
                    if self.queue and self.queue[0] is item:
                        self.queue.popleft()
                    if result == "sent":
                        self.sent += 1
                    else:
                        self.dropped += 1
                    self._cond.notify_all()
            if result == "retry":
                self._stop.wait(backoff)
                backoff = min(backoff * 2, self.max_backoff)
            else:
                backoff = 0.5
