from datetime import UTC, datetime

import cv2
import numpy as np
import pytest
from videos import ROOT, plate_box_at, scene_at

from anpr_core.pipeline import Pipeline
from anpr_core.types import PlateBox, TextRead
from gate_worker.capture import Frame, LatestFrameReader
from gate_worker.config import WorkerSettings
from gate_worker.main import Worker, roi_pixels

WALL = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)


class MovingDetector:
    """Finds the synthetic plate where the scene put it (no model)."""

    version = "det-fake"

    def __init__(self):
        self.step = 0
        self.calls = []

    def detect(self, image):
        self.calls.append(image.shape)
        if self.step >= 30:
            return []
        return [PlateBox(plate_box_at(self.step), 0.9)]


class Recognizer:
    version = "ocr-fake"

    def __init__(self, text="MH12AB1234", fail=False):
        self.text, self.fail = text, fail

    def recognize(self, crops):
        if self.fail:
            raise RuntimeError("model crashed")
        return [TextRead(self.text, 0.95, [0.95] * len(self.text)) for _ in crops]


def run(worker: Worker, detector: MovingDetector, steps: int = 45, dt: float = 0.1):
    for step in range(steps):
        detector.step = step
        image = scene_at(step) if step < 30 else np.zeros((480, 640, 3), np.uint8)
        frame = Frame(image, step + 1, step * dt)
        if worker.due(frame):
            worker.process(frame, now=step * dt, wall=WALL)
    worker.finish()


def make_worker(recognizer=None, **settings):
    sent = []
    detector = MovingDetector()
    pipeline = Pipeline(detector, recognizer or Recognizer())
    s = WorkerSettings(**({"detect_every_n": 1, "min_quality": 0.0} | settings))
    worker = Worker(s, pipeline, lambda read, crop: sent.append((read, crop)))
    return worker, detector, sent


def test_one_vehicle_gives_one_post():
    worker, detector, sent = make_worker()
    run(worker, detector)
    assert len(sent) == 1
    read, crop = sent[0]
    assert read["normalized"] == "MH12AB1234" and read["format_valid"] is True
    assert read["frames_used"] == 3  # best K = 3
    assert read["track_key"] == f"1:{worker.run_id}:1"
    assert read["captured_at"] == WALL.isoformat()
    assert read["source"] == "live" and read["model_version"] == "det-fake+ocr-fake"
    assert set(read["latency_ms"]) == {"detect", "ocr", "grammar"}
    assert crop.startswith(b"\xff\xd8\xff")


def test_detect_every_n_frames():
    worker, detector, sent = make_worker(detect_every_n=3)
    run(worker, detector)
    assert len(detector.calls) == 15 and len(sent) == 1


def test_roi_limits_detection_area():
    worker, detector, _ = make_worker(roi=(0.25, 0.5, 1.0, 1.0))
    detector.step = 0
    worker.process(Frame(scene_at(0), 1, 0.0), now=0.0, wall=WALL)
    assert detector.calls == [(240, 480, 3)]
    assert roi_pixels((0.25, 0.5, 1.0, 1.0), 640, 480) == (160, 240, 640, 480)


def test_ocr_failure_still_posts_empty_read():
    worker, detector, sent = make_worker(Recognizer(fail=True))
    run(worker, detector)
    read, crop = sent[0]
    assert (read["normalized"], read["confidence"], read["format_valid"]) == ("", 0.0, False)
    assert crop is not None  # the guard still sees the vehicle


def test_unreadable_plate_still_posts():
    worker, detector, sent = make_worker(Recognizer(text=""))
    run(worker, detector)
    assert len(sent) == 1 and sent[0][0]["normalized"] == ""


def test_whole_run_on_video_with_real_models(video):
    pytest.importorskip("onnxruntime")
    models = ROOT / "models"
    if not (models / "manifest.json").is_file():
        pytest.skip("models not downloaded")
    from anpr_core.models import load_pipeline

    sent = []
    settings = WorkerSettings(detect_every_n=1)
    worker = Worker(
        settings, load_pipeline(models), lambda r, c: sent.append((r, c)), source_kind="video"
    )
    reader = LatestFrameReader(str(video), realtime=False).start()
    seen = 0
    while (frame := reader.read(after_seq=seen, timeout=5)) is not None:
        seen = frame.seq
        if worker.due(frame):
            worker.process(frame, now=frame.seq / reader.fps)
    worker.finish()
    reader.stop()
    assert len(sent) == 1, [r["normalized"] for r, _ in sent]
    read, crop = sent[0]
    assert read["normalized"] == "MH12AB1234" and read["format_valid"]
    assert read["frames_used"] >= 2 and read["source"] == "video"
    assert cv2.imdecode(np.frombuffer(crop, np.uint8), cv2.IMREAD_COLOR) is not None
