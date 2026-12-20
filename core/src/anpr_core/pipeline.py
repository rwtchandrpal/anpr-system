"""Single-photo recognition pipeline (PRD R-1). To be implemented in Phase 1."""

from dataclasses import dataclass


@dataclass
class PlateRead:
    raw_text: str
    normalized: str
    confidence: float
    box: tuple[int, int, int, int]  # x1, y1, x2, y2
    format_valid: bool


def read_plate(image) -> PlateRead | None:
    """Detect and read the plate in one vehicle image. Returns None if no plate is found."""
    raise NotImplementedError("Phase 1: detector + OCR + grammar")
