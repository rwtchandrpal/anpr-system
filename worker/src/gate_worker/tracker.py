"""ByteTrack-style plate tracker (VID-04).

Each frame's detections are matched to existing tracks by IoU in two rounds, as in
ByteTrack: first the confident detections, then the weak ones (which keeps a track alive
through a blurry frame without starting new tracks from noise). New tracks start only from
confident detections. A track not matched for ``max_lost_frames`` processed frames ends.

Written here instead of using Ultralytics' tracker because our detector is a plain ONNX model
and the worker should not need torch. Matching is greedy by IoU, which is enough for one gate
lane with a few vehicles in view.
"""

from dataclasses import dataclass, field

from anpr_core.types import PlateBox

Box = tuple[int, int, int, int]


def iou(a: Box, b: Box) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


@dataclass
class Track:
    id: int
    box: Box
    score: float
    hits: int = 1
    lost: int = 0
    velocity: tuple[float, float] = (0.0, 0.0)

    def predicted(self) -> Box:
        """Box moved by the last observed motion (constant-velocity guess)."""
        dx, dy = self.velocity
        x1, y1, x2, y2 = self.box
        return (int(x1 + dx), int(y1 + dy), int(x2 + dx), int(y2 + dy))

    def update(self, box: Box, score: float) -> None:
        cx_old, cy_old = (self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        self.velocity = (cx - cx_old, cy - cy_old)
        self.box, self.score = box, score
        self.hits += 1
        self.lost = 0


@dataclass
class TrackerConfig:
    high_score: float = 0.5
    low_score: float = 0.1
    match_iou: float = 0.2
    max_lost_frames: int = 10


@dataclass
class Tracker:
    config: TrackerConfig = field(default_factory=TrackerConfig)
    tracks: list[Track] = field(default_factory=list)
    _next_id: int = 1

    def update(
        self, detections: list[PlateBox]
    ) -> tuple[list[tuple[Track, PlateBox]], list[Track]]:
        """Match one frame's detections. Returns (matched (track, detection) pairs, tracks
        that ended this frame)."""
        cfg = self.config
        high = [d for d in detections if d.score >= cfg.high_score]
        low = [d for d in detections if cfg.low_score <= d.score < cfg.high_score]

        matched: list[tuple[Track, PlateBox]] = []
        unmatched = list(self.tracks)
        for group in (high, low):
            pairs = sorted(
                (
                    (iou(t.predicted(), d.xyxy), ti, di)
                    for ti, t in enumerate(unmatched)
                    for di, d in enumerate(group)
                ),
                reverse=True,
            )
            used_t: set[int] = set()
            used_d: set[int] = set()
            for value, ti, di in pairs:
                if value < cfg.match_iou:
                    break
                if ti in used_t or di in used_d:
                    continue
                used_t.add(ti)
                used_d.add(di)
                track, det = unmatched[ti], group[di]
                track.update(det.xyxy, det.score)
                matched.append((track, det))
            unmatched = [t for i, t in enumerate(unmatched) if i not in used_t]
            if group is high:
                new = [d for i, d in enumerate(high) if i not in used_d]

        for det in new:
            track = Track(self._next_id, det.xyxy, det.score)
            self._next_id += 1
            self.tracks.append(track)
            matched.append((track, det))

        ended = []
        for track in unmatched:
            track.lost += 1
            if track.lost > cfg.max_lost_frames:
                ended.append(track)
        self.tracks = [t for t in self.tracks if t not in ended]
        return matched, ended
