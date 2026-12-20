"""Crop quality score for picking the best crops of a tracked vehicle (architecture §5.2).

The score is 0..1 and only ranks crops of the same vehicle; it is not a confidence.
It combines sharpness (variance of the Laplacian), size (taller plates have bigger
characters) and shape (a plate seen at a steep angle looks too narrow or too wide).
"""

import cv2
import numpy as np

SHARPNESS_FULL = 300.0
"""Laplacian variance treated as fully sharp."""
HEIGHT_FULL = 40
"""Plate crop height in pixels treated as fully big enough (characters about 20 px)."""
ASPECT_RANGE = (1.5, 6.0)
"""Width / height of a plate seen from the front: about 4.5 for one row, 2 for two rows."""


def crop_quality(crop: np.ndarray, detector_score: float = 1.0) -> float:
    if crop.size == 0 or crop.ndim < 2:
        return 0.0
    h, w = crop.shape[:2]
    if h < 4 or w < 4:
        return 0.0
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    sharpness = min(1.0, float(cv2.Laplacian(gray, cv2.CV_64F).var()) / SHARPNESS_FULL)
    size = min(1.0, h / HEIGHT_FULL)
    aspect = w / h
    low, high = ASPECT_RANGE
    shape = (
        1.0
        if low <= aspect <= high
        else max(0.0, 1.0 - abs(np.log(aspect / (low if aspect < low else high))))
    )
    score = (0.5 * sharpness + 0.3 * size + 0.2 * shape) * max(0.0, min(1.0, detector_score))
    return round(float(score), 4)
