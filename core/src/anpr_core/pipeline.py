"""Single-photo recognition pipeline (PRD R-1). ``read_plate`` is implemented in MVP-07."""

import numpy as np

from anpr_core.types import PlateRead


def read_plate(image: np.ndarray) -> PlateRead | None:
    """Detect and read the plate in one vehicle image. Returns None if no plate is found."""
    raise NotImplementedError("MVP-07: detector + OCR + grammar")
