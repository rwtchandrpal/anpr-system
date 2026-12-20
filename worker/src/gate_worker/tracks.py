"""Best-crop buffer per tracked vehicle and the emit rule (VID-05).

Each track keeps its best K crops by quality. A track is read **once**, at the first of:
K crops of at least ``min_quality``; the track ended (vehicle left); or ``emit_after``
seconds since it was first seen (keeps time to Allow/Check under ~2 s, PRD §7).
A track that never had a usable crop is dropped without a read.
"""

from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

from anpr_core.types import PlateBox


@dataclass(order=True)
class Crop:
    quality: float
    seq: int
    image: np.ndarray = field(compare=False)
    box: PlateBox = field(compare=False)


@dataclass
class TrackBuffer:
    track_id: int
    first_seen: float
    captured_at: datetime
    """Wall-clock time of the first sighting (UTC); saved as the entry time."""
    crops: list[Crop] = field(default_factory=list)
    emitted: bool = False

    def add(self, crop: Crop, k: int) -> None:
        self.crops.append(crop)
        self.crops.sort(reverse=True)
        del self.crops[k:]

    def good(self, min_quality: float) -> list[Crop]:
        return [c for c in self.crops if c.quality >= min_quality]


@dataclass
class EmitRule:
    k: int = 3
    min_quality: float = 0.25
    emit_after: float = 1.5


class TrackBuffers:
    def __init__(self, rule: EmitRule):
        self.rule = rule
        self.buffers: dict[int, TrackBuffer] = {}

    def add(self, track_id: int, crop: Crop, now: float, wall: datetime) -> None:
        buf = self.buffers.get(track_id)
        if buf is None:
            buf = self.buffers[track_id] = TrackBuffer(track_id, now, wall)
        if not buf.emitted:
            buf.add(crop, self.rule.k)

    def ready(self, now: float, ended: set[int]) -> list[TrackBuffer]:
        """Buffers to read now. Each track is returned at most once; ended tracks are
        forgotten."""
        out = []
        for track_id, buf in list(self.buffers.items()):
            gone = track_id in ended
            if not buf.emitted and buf.crops:
                full = len(buf.good(self.rule.min_quality)) >= self.rule.k
                timed_out = now - buf.first_seen >= self.rule.emit_after
                if full or gone or timed_out:
                    buf.emitted = True
                    out.append(buf)
            if gone:
                del self.buffers[track_id]
        return out

    def flush(self) -> list[TrackBuffer]:
        """At the end of a video: everything not yet read."""
        out = [b for b in self.buffers.values() if not b.emitted and b.crops]
        for buf in out:
            buf.emitted = True
        self.buffers.clear()
        return out
