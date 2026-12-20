import numpy as np
import pytest

from anpr_core.pipeline import Pipeline, crop_box
from anpr_core.types import PlateBox, TextRead


class Detector:
    version = "det-fake"

    def __init__(self, boxes):
        self.boxes = boxes

    def detect(self, image):
        return self.boxes


class Recognizer:
    version = "ocr-fake"

    def __init__(self, texts):
        self.texts = texts
        self.batches = []

    def recognize(self, crops):
        self.batches.append(len(crops))
        return [TextRead(t, c, [c] * len(t)) for t, c in self.texts[: len(crops)]]


IMAGE = np.zeros((100, 200, 3), dtype=np.uint8)


def test_no_plate_returns_none():
    assert Pipeline(Detector([]), Recognizer([])).read_plate(IMAGE) is None


def test_reads_and_validates_one_plate():
    pipeline = Pipeline(
        Detector([PlateBox((10, 10, 110, 40), 0.9)]), Recognizer([("MH 12 AB 1234", 0.93)])
    )
    read = pipeline.read_plate(IMAGE)
    assert read is not None
    assert read.raw_text == "MH 12 AB 1234"
    assert read.normalized == "MH12AB1234" and read.plate == "MH12AB1234"
    assert read.format_valid and read.plate_format == "standard"
    assert read.confidence == 0.93
    assert read.model_version == "det-fake+ocr-fake"
    assert read.frames_used == 1
    assert set(read.latency_ms) == {"detect", "ocr", "grammar"}
    assert read.crop.shape[0] > 0


def test_prefers_valid_plate_then_confidence():
    boxes = [
        PlateBox((0, 0, 50, 20), 0.95),
        PlateBox((60, 0, 120, 20), 0.6),
        PlateBox((0, 50, 50, 70), 0.5),
    ]
    texts = [("NOTAPLATE", 0.99), ("KA01MJ2022", 0.7), ("MH12AB1234", 0.95)]
    recognizer = Recognizer(texts)
    read = Pipeline(Detector(boxes), recognizer).read_plate(IMAGE)
    assert read.normalized == "MH12AB1234"  # 0.95*0.5 > 0.7*0.6, both valid
    assert recognizer.batches == [3]  # one batched OCR call


def test_ignores_empty_boxes_and_limits_count():
    boxes = [PlateBox((5, 5, 5, 20), 0.99)] + [PlateBox((0, 0, 40, 20), 0.5)] * 5
    recognizer = Recognizer([("MH12AB1234", 0.9)] * 5)
    Pipeline(Detector(boxes), recognizer).read_plate(IMAGE)
    assert recognizer.batches == [3]


def test_unreadable_text_still_returns_read():
    read = Pipeline(Detector([PlateBox((0, 0, 40, 20), 0.9)]), Recognizer([("", 0.1)]))
    result = read.read_plate(IMAGE)
    assert result.normalized == "" and not result.format_valid


def test_crop_is_padded_and_clipped():
    crop = crop_box(IMAGE, PlateBox((0, 0, 100, 50), 1.0), pad=0.1)
    assert crop.shape[:2] == (55, 110)


def test_lookalike_is_corrected_but_raw_text_kept():
    pipeline = Pipeline(
        Detector([PlateBox((10, 10, 110, 40), 0.9)]), Recognizer([("MH12AB12O4", 0.95)])
    )
    read = pipeline.read_plate(IMAGE)
    assert read.raw_text == "MH12AB12O4" and read.normalized == "MH12AB12O4"
    assert read.corrected == "MH12AB1204" and read.plate == "MH12AB1204"
    assert read.corrections == ["pos9:O->0"]
    assert read.format_valid
    assert read.confidence == pytest.approx(0.90)  # 0.95 minus one correction penalty


class TestReadTrack:
    def test_votes_over_crops(self):
        rec = Recognizer([("MH12AB1234", 0.9), ("MH12A81234", 0.9), ("MH12AB1234", 0.9)])
        pipeline = Pipeline(Detector([]), rec)
        crops = [np.full((20, 80, 3), i, dtype=np.uint8) for i in range(3)]
        read = pipeline.read_track(crops)
        assert rec.batches == [3]  # one batched OCR call
        assert read.plate == "MH12AB1234" and read.format_valid
        assert read.frames_used == 3
        assert read.raw_text == "MH12AB1234 | MH12A81234 | MH12AB1234"
        assert read.confidence == pytest.approx(0.6)  # 2 of 3 agree at position 6
        assert read.crop is crops[0]
        assert set(read.latency_ms) == {"ocr", "grammar"}

    def test_grammar_runs_after_voting(self):
        rec = Recognizer([("MH12AB12O4", 0.95), ("MH12AB12O4", 0.95)])
        read = Pipeline(Detector([]), rec).read_track([np.ones((20, 80, 3), np.uint8)] * 2)
        assert read.corrected == "MH12AB1204" and read.corrections == ["pos9:O->0"]
        assert read.confidence == pytest.approx(0.90)

    def test_no_crops_or_no_text(self):
        pipeline = Pipeline(Detector([]), Recognizer([("", 0.9)]))
        assert pipeline.read_track([]) is None
        assert pipeline.read_track([np.zeros((0, 0, 3), np.uint8)]) is None
        assert pipeline.read_track([np.ones((20, 80, 3), np.uint8)]) is None
