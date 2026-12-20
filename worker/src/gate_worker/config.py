"""Worker settings from environment variables (and ``.env``); see ``.env.example``."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: Path = Path(".env")) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _roi(text: str) -> tuple[float, float, float, float]:
    """``x1,y1,x2,y2`` as fractions of the frame (0..1). Empty means the whole frame."""
    if not text.strip():
        return (0.0, 0.0, 1.0, 1.0)
    parts = [float(p) for p in text.split(",")]
    if len(parts) != 4:
        raise ValueError("ROI must be x1,y1,x2,y2")
    x1, y1, x2, y2 = parts
    if not (0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
        raise ValueError("ROI values must be fractions with x1 < x2 and y1 < y2")
    return (x1, y1, x2, y2)


@dataclass
class WorkerSettings:
    api_url: str = "http://127.0.0.1:8000"
    """127.0.0.1, not localhost: on Windows, httpx tries IPv6 first and loses ~2 s per
    connection when the API listens on IPv4 only."""
    worker_token: str = ""
    camera_id: int = 1
    camera_name: str = "Main gate"
    video_source: str = "0"
    model_dir: str = "./models"
    detect_every_n: int = 3
    """Run detection on every Nth frame read (aim for 5–10 processed fps)."""
    roi: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)
    best_k: int = 3
    """Crops kept per vehicle; a track is read once it has this many good crops."""
    min_quality: float = 0.25
    emit_after_seconds: float = 1.5
    queue_max: int = 500
    ort_threads: int | None = None
    """ONNX Runtime threads per model; None lets it pick (one per physical core)."""
    heartbeat_seconds: float = 5.0
    realtime: bool = True
    """For video files: play at the file's frame rate (like a camera). False = as fast as
    possible, processing every frame read."""
    extra: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "WorkerSettings":
        values = {**_load_dotenv(), **os.environ} if env is None else env

        def get(name: str, default: str) -> str:
            return values.get(name, default)

        return cls(
            api_url=get("API_URL", cls.api_url).rstrip("/"),
            worker_token=get("WORKER_TOKEN", ""),
            camera_id=int(get("CAMERA_ID", "1")),
            camera_name=get("CAMERA_NAME", cls.camera_name),
            video_source=get("CAMERA_SOURCE", cls.video_source),
            model_dir=get("MODEL_DIR", cls.model_dir),
            detect_every_n=max(1, int(get("DETECT_EVERY_N", "3"))),
            roi=_roi(get("ROI", "")),
            best_k=max(1, int(get("BEST_K", "3"))),
            min_quality=float(get("MIN_CROP_QUALITY", "0.25")),
            emit_after_seconds=float(get("EMIT_AFTER_SECONDS", "1.5")),
            queue_max=int(get("WORKER_QUEUE_MAX", "500")),
            ort_threads=int(get("ORT_THREADS", "0")) or None,
        )
