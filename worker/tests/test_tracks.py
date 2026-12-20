from datetime import UTC, datetime

import numpy as np

from anpr_core.types import PlateBox
from gate_worker.tracks import Crop, EmitRule, TrackBuffers

WALL = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)
BOX = PlateBox((0, 0, 10, 10), 0.9)


def crop(q: float, seq: int = 0) -> Crop:
    return Crop(q, seq, np.zeros((10, 40, 3), np.uint8), BOX)


def test_keeps_best_k_sorted():
    bufs = TrackBuffers(EmitRule(k=2, min_quality=0.9, emit_after=10))
    for i, q in enumerate([0.3, 0.8, 0.5]):
        bufs.add(1, crop(q, i), now=0.0, wall=WALL)
    assert [c.quality for c in bufs.buffers[1].crops] == [0.8, 0.5]


def test_emits_when_k_good_crops():
    bufs = TrackBuffers(EmitRule(k=2, min_quality=0.5, emit_after=10))
    bufs.add(1, crop(0.6), 0.0, WALL)
    assert bufs.ready(0.1, set()) == []
    bufs.add(1, crop(0.7), 0.2, WALL)
    ready = bufs.ready(0.2, set())
    assert [b.track_id for b in ready] == [1]
    assert ready[0].captured_at == WALL


def test_emits_on_timeout_and_on_track_end():
    bufs = TrackBuffers(EmitRule(k=5, min_quality=0.5, emit_after=1.5))
    bufs.add(1, crop(0.6), 0.0, WALL)
    bufs.add(2, crop(0.6), 1.0, WALL)
    assert [b.track_id for b in bufs.ready(1.5, set())] == [1]
    assert [b.track_id for b in bufs.ready(1.6, {2})] == [2]
    assert 2 not in bufs.buffers


def test_each_track_emits_exactly_once():
    bufs = TrackBuffers(EmitRule(k=1, min_quality=0.0, emit_after=1.5))
    emitted = []
    for step in range(20):
        bufs.add(1, crop(0.5, step), step * 0.1, WALL)
        emitted += bufs.ready(step * 0.1, set())
    emitted += bufs.ready(5.0, {1})
    emitted += bufs.flush()
    assert len(emitted) == 1


def test_flush_reads_waiting_tracks():
    bufs = TrackBuffers(EmitRule(k=5, min_quality=0.5, emit_after=10))
    bufs.add(1, crop(0.6), 0.0, WALL)
    assert [b.track_id for b in bufs.flush()] == [1]
    assert bufs.flush() == []
