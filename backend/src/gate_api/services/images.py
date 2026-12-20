"""Plate crop storage (architecture §10, D12).

Files go under ``MEDIA_DIR/crops/YYYY/MM/DD/<random uuid>.jpg``. Only the path relative to
``MEDIA_DIR`` is stored, and files are served only through an authenticated endpoint.
"""

import uuid
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from gate_api.config import settings


def media_root() -> Path:
    return Path(settings.media_dir).resolve()


def save_crop(image: np.ndarray, when: datetime) -> str:
    """Encode a BGR image as JPEG and save it. Returns the path relative to MEDIA_DIR."""
    ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok:
        raise ValueError("Could not encode crop as JPEG")
    return save_jpeg(encoded.tobytes(), when)


def save_jpeg(data: bytes, when: datetime) -> str:
    relative = Path("crops", f"{when:%Y}", f"{when:%m}", f"{when:%d}", f"{uuid.uuid4().hex}.jpg")
    target = media_root() / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return relative.as_posix()


def resolve(relative: str) -> Path:
    """Absolute path of a stored file. Refuses anything outside MEDIA_DIR."""
    root = media_root()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Path outside media directory")
    return path
