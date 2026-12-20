"""Plate detectors. Implementations live in their own modules (e.g. ``yolo_onnx``)."""

from typing import Protocol

import numpy as np

from anpr_core.types import PlateBox


class Detector(Protocol):
    """Finds number plates in an image."""

    version: str
    """Model version tag stored with every entry, e.g. ``det-yolo11n-v3``."""

    def detect(self, image: np.ndarray) -> list[PlateBox]:
        """Return the plates found in a BGR image, best first. Empty list if none."""
        ...


__all__ = ["Detector"]
