import numpy as np

from anpr_core.detect import Detector
from anpr_core.ocr import Recognizer
from anpr_core.types import PlateBox, PlateRead, TextRead


class _FakeDetector:
    version = "det-fake"

    def detect(self, image: np.ndarray) -> list[PlateBox]:
        return [PlateBox(xyxy=(0, 0, 10, 5), score=0.9)]


class _FakeRecognizer:
    version = "ocr-fake"

    def recognize(self, crops: list[np.ndarray]) -> list[TextRead]:
        return [TextRead("MH12AB1234", 0.95, [0.95] * 10) for _ in crops]


def test_fakes_satisfy_protocols():
    detector: Detector = _FakeDetector()
    recognizer: Recognizer = _FakeRecognizer()
    image = np.zeros((20, 20, 3), dtype=np.uint8)
    assert detector.detect(image)[0].score == 0.9
    assert recognizer.recognize([image, image])[1].text == "MH12AB1234"


def _read(corrected: str | None) -> PlateRead:
    return PlateRead(
        raw_text="MH12AB1234",
        normalized="MH12AB1234",
        corrected=corrected,
        corrections=[],
        plate_format="standard",
        format_valid=True,
        confidence=0.9,
        char_confidences=[0.9] * 10,
        box=PlateBox(xyxy=(0, 0, 1, 1), score=0.9),
        crop=np.zeros((1, 1, 3), dtype=np.uint8),
        frames_used=1,
        model_version="det-fake+ocr-fake",
    )


def test_plate_prefers_corrected_text():
    assert _read(None).plate == "MH12AB1234"
    assert _read("MH12AB1284").plate == "MH12AB1284"
