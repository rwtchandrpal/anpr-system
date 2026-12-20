"""Inference worker (PRD R-7 to R-10, architecture §5.2).

    gate-worker [--source 0|rtsp://...|video.mp4] [--api-url URL] [--no-realtime]

frames (latest only) → every Nth: detect in the ROI → track → best K crops per vehicle →
read once per vehicle (OCR on K crops → vote → grammar) → post to the API (queued).
The worker never decides Allow/Check: the API does. A vehicle whose plate cannot be read
is still posted (empty read) so the guard sees a Check.
"""

import argparse
import logging
import statistics
import threading
import time
import uuid
from datetime import UTC, datetime
from typing import Any

import cv2
import numpy as np

from anpr_core.pipeline import Pipeline, crop_box
from anpr_core.quality import crop_quality
from anpr_core.types import PlateBox, PlateRead
from gate_worker.capture import Frame, LatestFrameReader
from gate_worker.client import ApiClient
from gate_worker.config import WorkerSettings
from gate_worker.tracker import Tracker
from gate_worker.tracks import Crop, EmitRule, TrackBuffer, TrackBuffers

log = logging.getLogger("gate_worker")

JPEG_QUALITY = 90


def roi_pixels(roi: tuple[float, float, float, float], w: int, h: int) -> tuple[int, ...]:
    x1, y1, x2, y2 = roi
    return (int(x1 * w), int(y1 * h), int(x2 * w), int(y2 * h))


def encode_jpeg(image: np.ndarray) -> bytes | None:
    if image is None or image.size == 0:
        return None
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    return buf.tobytes() if ok else None


class Worker:
    """Frame processing without I/O, so it can be tested with fake models and clients."""

    def __init__(
        self, settings: WorkerSettings, pipeline: Pipeline, submit, *, source_kind: str = "live"
    ):
        self.settings = settings
        self.pipeline = pipeline
        self.submit = submit
        self.source_kind = source_kind
        self.run_id = uuid.uuid4().hex[:8]
        self.tracker = Tracker()
        self.buffers = TrackBuffers(
            EmitRule(settings.best_k, settings.min_quality, settings.emit_after_seconds)
        )
        self.last_seq = -(10**9)
        self.processed = 0
        self.detect_ms = 0.0
        # Per-stage times (ms) since the last take_timings(), for the log and gate-bench.
        self.timings: dict[str, list[float]] = {"detect": [], "track": [], "read": []}

    def due(self, frame: Frame) -> bool:
        return frame.seq - self.last_seq >= self.settings.detect_every_n

    def process(self, frame: Frame, now: float, wall: datetime | None = None) -> int:
        """Detect and track on one frame; read and submit vehicles that are ready.
        Returns how many vehicles were submitted."""
        self.last_seq = frame.seq
        self.processed += 1
        image = frame.image
        h, w = image.shape[:2]
        x1, y1, x2, y2 = roi_pixels(self.settings.roi, w, h)
        t = time.perf_counter()
        found = self.pipeline.detector.detect(image[y1:y2, x1:x2])
        self.detect_ms = round((time.perf_counter() - t) * 1000, 2)
        self.timings["detect"].append(self.detect_ms)
        t = time.perf_counter()
        boxes = [
            PlateBox((b.xyxy[0] + x1, b.xyxy[1] + y1, b.xyxy[2] + x1, b.xyxy[3] + y1), b.score)
            for b in found
            if b.xyxy[2] > b.xyxy[0] and b.xyxy[3] > b.xyxy[1]
        ]
        matched, ended = self.tracker.update(boxes)
        wall = wall or datetime.now(UTC)
        for track, box in matched:
            crop = crop_box(image, box)
            quality = crop_quality(crop, box.score)
            self.buffers.add(track.id, Crop(quality, frame.seq, crop, box), now, wall)
        ready = self.buffers.ready(now, {t.id for t in ended})
        self.timings["track"].append((time.perf_counter() - t) * 1000)
        for buf in ready:
            self.emit(buf)
        return len(ready)

    def finish(self) -> int:
        """End of a video: read every vehicle still waiting."""
        ready = self.buffers.flush()
        for buf in ready:
            self.emit(buf)
        return len(ready)

    def take_timings(self) -> dict[str, list[float]]:
        """Stage times since the last call, and start counting afresh."""
        taken = self.timings
        self.timings = {k: [] for k in taken}
        return taken

    def emit(self, buf: TrackBuffer) -> None:
        t = time.perf_counter()
        crops = [c.image for c in buf.crops]
        try:
            read = self.pipeline.read_track(crops, [c.box for c in buf.crops])
        except Exception:  # fail to Check: the API gets an empty read
            log.exception("Reading track %s failed", buf.track_id)
            read = None
        payload = self.payload(buf, read)
        jpeg = encode_jpeg(read.crop if read else crops[0])
        self.timings["read"].append((time.perf_counter() - t) * 1000)
        self.submit(payload, jpeg)
        log.info(
            "track %s -> %s (conf %.2f, %d reads)",
            buf.track_id,
            payload["corrected"] or payload["normalized"] or "<unread>",
            payload["confidence"],
            payload["frames_used"],
        )

    def payload(self, buf: TrackBuffer, read: PlateRead | None) -> dict[str, Any]:
        base = {
            "camera_id": self.settings.camera_id,
            "source": self.source_kind,
            "track_key": f"{self.settings.camera_id}:{self.run_id}:{buf.track_id}",
            "captured_at": buf.captured_at.isoformat(),
            "model_version": self.pipeline.model_version,
        }
        if read is None:
            return base | {
                "raw_text": "",
                "normalized": "",
                "corrected": None,
                "corrections": [],
                "plate_format": "unknown",
                "format_valid": False,
                "confidence": 0.0,
                "char_confidences": [],
                "frames_used": 0,
                "latency_ms": {},
            }
        return base | {
            "raw_text": read.raw_text,
            "normalized": read.normalized,
            "corrected": read.corrected,
            "corrections": list(read.corrections),
            "plate_format": read.plate_format,
            "format_valid": read.format_valid,
            "confidence": float(read.confidence),
            "char_confidences": [float(c) for c in read.char_confidences],
            "frames_used": read.frames_used,
            "latency_ms": {"detect": self.detect_ms, **read.latency_ms},
        }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run plate recognition on a camera or video.")
    parser.add_argument("--source", help="Camera index, RTSP URL or video file (CAMERA_SOURCE)")
    parser.add_argument("--api-url", help="Backend base URL (API_URL)")
    parser.add_argument("--camera-id", type=int, help="Camera id (CAMERA_ID)")
    parser.add_argument(
        "--no-realtime", action="store_true", help="Video files: process every frame, no pacing"
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser.parse_args(argv)


def _heartbeats(client: ApiClient, reader: LatestFrameReader, worker: Worker, stop, every: float):
    last_count, last_t = 0, time.monotonic()
    wait = 0.5  # first heartbeat right after start-up, then every ``every`` seconds
    while not stop.wait(wait):
        wait = every
        now = time.monotonic()
        fps = (worker.processed - last_count) / (now - last_t)
        last_count, last_t = worker.processed, now
        stages = ", ".join(
            f"{name} {statistics.median(ms):.0f} ms"
            for name, ms in worker.take_timings().items()
            if ms
        )
        log.info(
            "processed %.1f fps, queue %d, sent %d%s",
            fps,
            len(client.queue),
            client.sent,
            f" (median {stages})" if stages else "",
        )
        if reader.connected:  # no heartbeat while the camera is down → shows offline
            client.heartbeat(
                {
                    "camera_id": worker.settings.camera_id,
                    "name": worker.settings.camera_name,
                    "fps": round(fps, 2),
                    "queue_size": len(client.queue),
                    "worker_run_id": worker.run_id,
                }
            )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = WorkerSettings.from_env()
    if args.source:
        settings.video_source = args.source
    if args.api_url:
        settings.api_url = args.api_url.rstrip("/")
    if args.camera_id:
        settings.camera_id = args.camera_id
    if len(settings.worker_token) < 24:
        log.error("WORKER_TOKEN is missing or too short (set it in .env, same as the API)")
        return 2

    from anpr_core.models import load_pipeline

    pipeline = load_pipeline(settings.model_dir, threads=settings.ort_threads)
    reader = LatestFrameReader(settings.video_source, realtime=not args.no_realtime).start()
    client = ApiClient(settings.api_url, settings.worker_token, queue_max=settings.queue_max)
    client.start()
    worker = Worker(
        settings, pipeline, client.submit, source_kind="video" if reader.file else "live"
    )
    stop = threading.Event()
    threading.Thread(
        target=_heartbeats,
        args=(client, reader, worker, stop, settings.heartbeat_seconds),
        daemon=True,
    ).start()
    log.info(
        "Worker %s on %s (model %s)", worker.run_id, settings.video_source, pipeline.model_version
    )

    try:
        seen = 0
        while True:
            frame = reader.read(after_seq=seen, timeout=2)
            if frame is None:
                if reader.finished.is_set():
                    break
                continue
            seen = frame.seq
            if not worker.due(frame):
                continue
            # Video time for files processed faster than real time; the clock otherwise.
            now = frame.seq / reader.fps if not reader.realtime else frame.t
            worker.process(frame, now)
        worker.finish()
        if not client.drain(timeout=60):
            log.error("API unreachable: %d reads not sent", len(client.queue))
            return 1
        return 0
    except KeyboardInterrupt:
        log.info("Stopping")
        worker.finish()
        client.drain(timeout=10)
        return 0
    finally:
        stop.set()
        reader.stop()
        client.stop()


if __name__ == "__main__":
    raise SystemExit(main())
