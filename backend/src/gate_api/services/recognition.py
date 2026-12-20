"""Recognition engine held by the API process (single-photo mode, architecture §5.1).

Models load once at start-up. If they fail to load, ``/health`` reports it and recognition
endpoints answer 503; nothing is ever allowed (D6).
"""

import logging
from dataclasses import dataclass
from typing import Protocol

import cv2
import numpy as np

from anpr_core.types import PlateRead
from gate_api.config import settings

log = logging.getLogger(__name__)


class PlateReader(Protocol):
    model_version: str

    def read_plate(self, image: np.ndarray) -> PlateRead | None: ...


@dataclass
class Engine:
    reader: PlateReader | None
    error: str | None = None

    @property
    def loaded(self) -> bool:
        return self.reader is not None


def load_engine(model_dir: str) -> Engine:
    try:
        from anpr_core.models import load_pipeline

        pipeline = load_pipeline(model_dir)
    except Exception as exc:
        log.warning("Recognition models not loaded: %s", exc)
        return Engine(None, f"{type(exc).__name__}: {exc}")
    log.info("Recognition models loaded: %s", pipeline.model_version)
    return Engine(pipeline)


class BadImage(ValueError):
    pass


_JPEG = b"\xff\xd8\xff"
_PNG = b"\x89PNG\r\n\x1a\n"


def image_size(data: bytes) -> tuple[int, int] | None:
    """Width and height from a JPEG or PNG header, without decoding the pixels."""
    if data.startswith(_PNG):
        if len(data) < 24 or data[12:16] != b"IHDR":
            return None
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            return None
        marker = data[i + 1]
        if marker == 0xFF:  # fill byte
            i += 1
            continue
        if marker in (0x01, *range(0xD0, 0xD8)):  # markers without a length
            i += 2
            continue
        length = int.from_bytes(data[i + 2 : i + 4], "big")
        # Start-of-frame markers hold the size (C4, C8 and CC are other tables).
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if i + 9 > len(data):
                return None
            height = int.from_bytes(data[i + 5 : i + 7], "big")
            width = int.from_bytes(data[i + 7 : i + 9], "big")
            return width, height
        if length < 2:
            return None
        i += 2 + length
    return None


def decode_image(data: bytes) -> np.ndarray:
    """Decode an uploaded JPEG or PNG into a BGR array. Other types are refused."""
    if not (data.startswith(_JPEG) or data.startswith(_PNG)):
        raise BadImage("Upload a JPEG or PNG photo")
    size = image_size(data)
    if size is None:
        raise BadImage("The photo could not be read")
    if size[0] * size[1] > settings.max_image_megapixels * 1_000_000:
        raise BadImage(f"The photo is too large (over {settings.max_image_megapixels} megapixels)")
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise BadImage("The photo could not be read")
    return image
