"""Recognition pipeline (architecture §4.1).

Photo (PRD R-1): detect → crop → OCR (batched) → normalise → correct → pick the best plate.
Video (PRD R-8): ``read_track`` takes the best crops of one tracked vehicle → OCR (batched)
→ vote per character → correct.
The detector and recogniser are pluggable (``anpr_core.detect``, ``anpr_core.ocr``).
"""

import time
from dataclasses import dataclass

import numpy as np

from anpr_core.detect import Detector
from anpr_core.grammar import correct, corrected_confidence, normalize_with_confidences
from anpr_core.ocr import Recognizer
from anpr_core.types import PlateBox, PlateRead, TextRead
from anpr_core.vote import vote

MAX_PLATES = 3
"""Read at most this many detected plates per photo (best detector scores first)."""
CROP_PAD = 0.06
"""Padding added around each box, as a fraction of its width and height."""


def crop_box(image: np.ndarray, box: PlateBox, pad: float = CROP_PAD) -> np.ndarray:
    """Cut the box (plus a little padding) out of the image, clipped to its borders."""
    h, w = image.shape[:2]
    x1, y1, x2, y2 = box.xyxy
    px, py = int((x2 - x1) * pad), int((y2 - y1) * pad)
    x1, y1 = max(0, x1 - px), max(0, y1 - py)
    x2, y2 = min(w, x2 + px), min(h, y2 + py)
    return image[y1:y2, x1:x2].copy()


@dataclass
class Pipeline:
    detector: Detector
    recognizer: Recognizer

    @property
    def model_version(self) -> str:
        return f"{self.detector.version}+{self.recognizer.version}"

    def read_plate(self, image: np.ndarray) -> PlateRead | None:
        """Read the plate in one vehicle photo. Returns None if no plate is found.

        When several plates are found, the one with a valid format wins, then the one with
        the highest combined detector and OCR confidence.
        """
        latency: dict[str, float] = {}
        t = time.perf_counter()
        boxes = sorted(self.detector.detect(image), key=lambda b: b.score, reverse=True)
        latency["detect"] = _ms(t)
        boxes = [b for b in boxes if b.xyxy[2] > b.xyxy[0] and b.xyxy[3] > b.xyxy[1]]
        if not boxes:
            return None
        boxes = boxes[:MAX_PLATES]

        crops = [crop_box(image, b) for b in boxes]
        t = time.perf_counter()
        texts = self.recognizer.recognize(crops)
        latency["ocr"] = _ms(t)

        t = time.perf_counter()
        reads = [self._build(b, c, r) for b, c, r in zip(boxes, crops, texts, strict=True)]
        best = max(reads, key=lambda r: (r.format_valid, r.confidence * r.box.score))
        latency["grammar"] = _ms(t)
        best.latency_ms = latency
        return best

    def read_track(
        self, crops: list[np.ndarray], boxes: list[PlateBox] | None = None
    ) -> PlateRead | None:
        """Read one vehicle from several crops (best first). Returns None if no crop gives
        any text. ``frames_used`` is the number of reads that voted."""
        crops = [c for c in crops if c.size]
        if not crops:
            return None
        latency: dict[str, float] = {}
        t = time.perf_counter()
        texts = self.recognizer.recognize(crops)
        latency["ocr"] = _ms(t)

        t = time.perf_counter()
        voted = vote(texts)
        if voted is None:
            return None
        fix = correct(voted.text, voted.char_confidences)
        latency["grammar"] = _ms(t)
        raw = " | ".join(r.text for r in texts)  # every read kept, never overwritten
        return PlateRead(
            raw_text=raw[:200],
            normalized=voted.text,
            corrected=fix.plate if fix.changed else None,
            corrections=list(fix.corrections),
            plate_format=fix.plate_format,
            format_valid=fix.format_valid,
            confidence=corrected_confidence(voted.confidence, fix),
            char_confidences=voted.char_confidences,
            box=boxes[0] if boxes else PlateBox((0, 0, 0, 0), 0.0),
            crop=crops[0],
            frames_used=voted.reads_used,
            model_version=self.model_version,
            latency_ms=latency,
        )

    def _build(self, box: PlateBox, crop: np.ndarray, text: TextRead) -> PlateRead:
        normalized, confs = normalize_with_confidences(text.text, text.char_confidences)
        fix = correct(normalized, confs)
        return PlateRead(
            raw_text=text.text,
            normalized=normalized,
            corrected=fix.plate if fix.changed else None,
            corrections=list(fix.corrections),
            plate_format=fix.plate_format,
            format_valid=fix.format_valid,
            confidence=corrected_confidence(float(text.confidence), fix),
            char_confidences=[float(c) for c in text.char_confidences],
            box=box,
            crop=crop,
            frames_used=1,
            model_version=self.model_version,
        )


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 2)
