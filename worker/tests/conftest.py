from pathlib import Path

import cv2
import numpy as np
import pytest
from videos import scene_at


@pytest.fixture
def video(tmp_path: Path) -> Path:
    """30 frames of the car passing, then 15 empty frames. MJPG AVI written by OpenCV."""
    path = tmp_path / "gate.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 15, (640, 480))
    if not writer.isOpened():
        pytest.skip("OpenCV cannot write MJPG video here")
    for step in range(30):
        writer.write(scene_at(step))
    empty = np.full((480, 640, 3), (70, 80, 90), np.uint8)
    for _ in range(15):
        writer.write(empty)
    writer.release()
    return path
