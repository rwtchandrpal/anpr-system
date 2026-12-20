"""Latest-frame reader (VID-02): a background thread keeps only the newest frame, so slow
processing skips frames instead of falling behind a buffered camera stream.

Sources: a webcam index (``"0"``), an RTSP/HTTP URL, or a video file. A camera or stream
that drops is reopened with backoff; a video file ends the reader.
"""

import logging
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Frame:
    image: np.ndarray
    seq: int
    """Increases by one per frame read from the source."""
    t: float
    """``time.monotonic()`` when the frame was read."""


def is_file(source: str) -> bool:
    return not source.isdigit() and "://" not in source and Path(source).exists()


def _open(source: str) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(int(source)) if source.isdigit() else cv2.VideoCapture(source)
    if cap.isOpened() and not is_file(source):
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


class LatestFrameReader:
    def __init__(self, source: str, *, realtime: bool = True, reconnect_max_s: float = 10.0):
        self.source = source
        self.file = is_file(source)
        # Files played "as fast as possible" must not skip frames, so the reader waits for
        # the consumer; in realtime mode (cameras, or files paced at their fps) it never waits.
        self.realtime = realtime or not self.file
        self.reconnect_max_s = reconnect_max_s
        self._cond = threading.Condition()
        self._frame: Frame | None = None
        self._taken = 0
        self._seq = 0
        self._stop = threading.Event()
        self.finished = threading.Event()
        self.connected = False
        self.fps = 25.0
        """Source frame rate (from the file or camera; 25 if unknown)."""
        self._thread = threading.Thread(target=self._run, name="frame-reader", daemon=True)

    def start(self) -> "LatestFrameReader":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        with self._cond:
            self._cond.notify_all()
        self._thread.join(timeout=5)

    def read(self, after_seq: int = 0, timeout: float = 2.0) -> Frame | None:
        """The newest frame with ``seq > after_seq``; None on timeout or when finished."""
        deadline = time.monotonic() + timeout
        with self._cond:
            while self._frame is None or self._frame.seq <= after_seq:
                left = deadline - time.monotonic()
                if (
                    left <= 0
                    or self.finished.is_set()
                    and (self._frame is None or self._frame.seq <= after_seq)
                ):
                    return None
                self._cond.wait(min(left, 0.1))
            self._taken = self._frame.seq
            self._cond.notify_all()
            return self._frame

    def _publish(self, image: np.ndarray) -> None:
        with self._cond:
            if not self.realtime:  # wait until the consumer took the previous frame
                while self._frame is not None and self._taken < self._frame.seq:
                    if self._stop.is_set():
                        return
                    self._cond.wait(0.1)
            self._seq += 1
            self._frame = Frame(image, self._seq, time.monotonic())
            self._cond.notify_all()

    def _run(self) -> None:
        backoff = 0.5
        try:
            while not self._stop.is_set():
                cap = _open(self.source)
                if not cap.isOpened():
                    self.connected = False
                    if self.file:
                        log.error("Cannot open video file %s", self.source)
                        return
                    log.warning("Cannot open %s; retrying in %.1f s", self.source, backoff)
                    self._stop.wait(backoff)
                    backoff = min(backoff * 2, self.reconnect_max_s)
                    continue
                self.connected = True
                backoff = 0.5
                fps = cap.get(cv2.CAP_PROP_FPS)
                self.fps = fps if fps and 1 <= fps <= 240 else 25.0
                interval = 1.0 / self.fps if self.file and self.realtime else 0.0
                next_t = time.monotonic()
                while not self._stop.is_set():
                    ok, image = cap.read()
                    if not ok:
                        break
                    if interval:
                        next_t += interval
                        delay = next_t - time.monotonic()
                        if delay > 0:
                            self._stop.wait(delay)
                    self._publish(image)
                cap.release()
                self.connected = False
                if self.file:
                    return
                log.warning("Lost %s; reconnecting", self.source)
        finally:
            self.finished.set()
            with self._cond:
                self._cond.notify_all()
