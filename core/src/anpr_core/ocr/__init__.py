"""Plate text recognisers. Implementations live in their own modules (e.g. ``fast_plate``)."""

from typing import Protocol

import numpy as np

from anpr_core.types import TextRead


class Recognizer(Protocol):
    """Reads the text on plate crops."""

    version: str
    """Model version tag stored with every entry, e.g. ``ocr-fpo-v2``."""

    def recognize(self, crops: list[np.ndarray]) -> list[TextRead]:
        """Read a batch of BGR plate crops. Returns one ``TextRead`` per crop, in order."""
        ...


__all__ = ["Recognizer"]
