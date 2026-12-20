"""Data types passed between pipeline stages (architecture §4.2)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np

PlateFormat = Literal["standard", "bh", "unknown"]


@dataclass
class PlateBox:
    """One plate found by a detector, in pixel coordinates of the input image."""

    xyxy: tuple[int, int, int, int]
    """Top-left and bottom-right corners: x1, y1, x2, y2."""
    score: float
    """Detector confidence, 0..1."""
    corners: np.ndarray | None = None
    """4x2 corner points, only if the detector predicts keypoints."""


@dataclass
class TextRead:
    """What a recogniser read from one plate crop."""

    text: str
    confidence: float
    """Whole-string confidence, 0..1."""
    char_confidences: list[float]
    """One confidence per character of ``text``."""
    candidates: list[tuple[str, float]] | None = None
    """Top-k alternative strings with scores, if the model provides them."""


@dataclass
class PlateRead:
    """Final result for one plate: raw OCR text plus normalised and validated forms.

    ``raw_text`` is never changed after OCR (architecture D11). Grammar corrections go in
    ``corrected`` and ``corrections`` so nothing is corrected silently (PRD R-5).
    """

    raw_text: str
    normalized: str
    corrected: str | None
    corrections: list[str]
    plate_format: PlateFormat
    format_valid: bool
    confidence: float
    char_confidences: list[float]
    box: PlateBox
    crop: np.ndarray
    frames_used: int
    model_version: str
    """``<detector>+<ocr>``, e.g. ``det-yolo11n-v3+ocr-fpo-v2``."""
    latency_ms: dict[str, float] = field(default_factory=dict)
    """Time spent in each stage, in milliseconds."""

    @property
    def plate(self) -> str:
        """The best plate text: the grammar-corrected form if any, else the normalised one."""
        return self.corrected or self.normalized
