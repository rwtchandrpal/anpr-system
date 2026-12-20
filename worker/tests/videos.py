"""Synthetic gate videos for worker tests: drawn at test time, no real plates."""

import importlib.util
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("synthetic", ROOT / "core/tests/synthetic.py")
synthetic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(synthetic)

SHIFT = 6
"""Pixels the car moves right per frame."""


def scene_at(step: int, text: str = "MH12AB1234") -> np.ndarray:
    """The synthetic car moved ``step * SHIFT`` px right; empty road once it has left."""
    scene = synthetic.plate_scene(text)
    m = np.float32([[1, 0, step * SHIFT], [0, 1, 0]])
    return cv2.warpAffine(scene, m, (640, 480), borderValue=(70, 80, 90))


def plate_box_at(step: int) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = synthetic.PLATE_BOX
    return (x1 + step * SHIFT, y1, x2 + step * SHIFT, y2)
