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


def decode_image(data: bytes) -> np.ndarray:
    """Decode an uploaded JPEG or PNG into a BGR array. Other types are refused."""
    if not (data.startswith(_JPEG) or data.startswith(_PNG)):
        raise BadImage("Upload a JPEG or PNG photo")
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise BadImage("The photo could not be read")
    return image
