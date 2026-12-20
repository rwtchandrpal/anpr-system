"""Synthetic test scenes drawn at test time: no real plates or people, nothing stored."""

import cv2
import numpy as np

PLATE_BOX = (220, 300, 420, 345)


def plate_scene(text: str) -> np.ndarray:
    """A grey background, a red 'car' and a white plate with black text, 640x480 BGR."""
    img = np.full((480, 640, 3), (70, 80, 90), np.uint8)
    cv2.rectangle(img, (120, 140), (520, 400), (40, 40, 160), -1)
    x1, y1, x2, y2 = PLATE_BOX
    cv2.rectangle(img, (x1, y1), (x2, y2), (255, 255, 255), -1)
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 0), 2)
    cv2.putText(
        img, text, (x1 + 8, y2 - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 0, 0), 2, cv2.LINE_AA
    )
    return img
