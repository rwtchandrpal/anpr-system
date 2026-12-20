"""Login rate limit (architecture §10): failed logins are counted per username+IP and per IP.

Counts live in memory, which is enough for the single API process the gate runs. A restart
clears them. Keying the username limit by IP as well means someone guessing from another
machine cannot lock a guard out of their own laptop.
"""

import threading
import time
from collections import deque
from collections.abc import Callable


class LoginLimiter:
    def __init__(
        self,
        max_per_user: int,
        max_per_ip: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_per_user = max_per_user
        self.max_per_ip = max_per_ip
        self.window = window_seconds
        self.clock = clock
        self._failures: dict[tuple[str, str], deque[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: tuple[str, str], now: float) -> deque[float]:
        times = self._failures.get(key)
        if times is None:
            return deque()
        while times and now - times[0] >= self.window:
            times.popleft()
        if not times:
            del self._failures[key]
        return times

    def retry_after(self, username: str, ip: str) -> int:
        """Seconds until this username+IP may try again; 0 if it may try now."""
        now = self.clock()
        with self._lock:
            waits = []
            for key, limit in (((username, ip), self.max_per_user), (("", ip), self.max_per_ip)):
                times = self._recent(key, now)
                if len(times) >= limit:
                    waits.append(times[-limit] + self.window - now)
            return max(1, int(max(waits) + 0.999)) if waits else 0

    def failed(self, username: str, ip: str) -> None:
        now = self.clock()
        with self._lock:
            for key in ((username, ip), ("", ip)):
                self._failures.setdefault(key, deque()).append(now)

    def succeeded(self, username: str, ip: str) -> None:
        with self._lock:
            self._failures.pop((username, ip), None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()


def from_settings() -> LoginLimiter:
    from gate_api.config import settings

    return LoginLimiter(
        settings.login_max_failures,
        settings.login_max_failures_per_ip,
        settings.login_window_minutes * 60,
    )


login_limiter = from_settings()
