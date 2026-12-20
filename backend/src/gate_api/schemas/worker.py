from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from gate_api.schemas.entries import EntryOut


class WorkerRead(BaseModel):
    """One vehicle read by the worker (after voting and grammar). ``plate_*`` may be empty
    when the vehicle was tracked but no plate could be read."""

    camera_id: int = Field(ge=1)
    source: Literal["video", "live"] = "live"
    track_key: str = Field(min_length=3, max_length=200)
    captured_at: datetime
    raw_text: str = Field(default="", max_length=200)  # all K reads, " | "-joined
    normalized: str = Field(default="", max_length=20)
    corrected: str | None = Field(default=None, max_length=20)
    corrections: list[str] = Field(default_factory=list, max_length=10)
    plate_format: str = "unknown"
    format_valid: bool = False
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    char_confidences: list[float] = Field(default_factory=list, max_length=20)
    frames_used: int = Field(default=1, ge=0, le=1000)
    model_version: str = Field(max_length=100)
    latency_ms: dict[str, float] = Field(default_factory=dict)


class WorkerEntryOut(BaseModel):
    created: bool
    """False when the track was already saved, or the plate was seen within the duplicate
    window; ``entry`` is then the existing entry."""
    entry: EntryOut


class Heartbeat(BaseModel):
    camera_id: int = Field(ge=1)
    name: str | None = Field(default=None, max_length=100)
    fps: float | None = Field(default=None, ge=0)
    queue_size: int | None = Field(default=None, ge=0)
    worker_run_id: str | None = Field(default=None, max_length=100)


class CameraStatus(BaseModel):
    camera_id: int
    name: str
    online: bool
    fps: float | None
    queue_size: int | None
    last_heartbeat_at: datetime | None


class ManualEntry(BaseModel):
    plate: str = Field(min_length=1, max_length=20)
