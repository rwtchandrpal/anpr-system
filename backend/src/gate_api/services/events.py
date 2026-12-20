"""In-process event bus for Server-Sent Events (architecture §8, D9).

One ``asyncio.Queue`` per connected browser. ``publish`` is safe to call from sync route
handlers (which run in a thread pool): it hands the event to the event loop. Enough for one
API process (D1); several processes would need Redis pub/sub.
"""

import asyncio
import json
import logging
from typing import Any

log = logging.getLogger(__name__)

QUEUE_SIZE = 200


class EventBus:
    def __init__(self) -> None:
        self._clients: set[asyncio.Queue[tuple[str, str]]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @property
    def client_count(self) -> int:
        return len(self._clients)

    def subscribe(self) -> asyncio.Queue[tuple[str, str]]:
        queue: asyncio.Queue[tuple[str, str]] = asyncio.Queue(QUEUE_SIZE)
        self._clients.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[tuple[str, str]]) -> None:
        self._clients.discard(queue)

    def publish(self, event: str, data: Any) -> None:
        """Send ``event`` to every connected client. Never raises."""
        if self._loop is None or self._loop.is_closed():
            return
        try:
            payload = json.dumps(data, default=str)
            self._loop.call_soon_threadsafe(self._fanout, event, payload)
        except Exception:  # a broken event must never break the request that sent it
            log.exception("Could not publish %s", event)

    def _fanout(self, event: str, payload: str) -> None:
        for queue in list(self._clients):
            if queue.full():  # a stuck client: drop its oldest event, it refetches on reconnect
                queue.get_nowait()
            queue.put_nowait((event, payload))


bus = EventBus()


def format_sse(event: str, data: str) -> str:
    return f"event: {event}\ndata: {data}\n\n"
