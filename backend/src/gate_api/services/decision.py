"""The Allow/Check rule (architecture §6). This is the only place it lives.

Allow only on an exact, confident, format-valid match with an active registered vehicle.
Everything else is Check. Any error gives Check ``SYSTEM_ERROR`` (fail to Check, D6).
"""

import logging
from dataclasses import dataclass
from datetime import date
from typing import Literal, Protocol

log = logging.getLogger(__name__)

DecisionValue = Literal["allow", "check"]
EntryType = Literal["registered", "visitor", "unknown"]

UNREADABLE = "UNREADABLE"
INVALID_FORMAT = "INVALID_FORMAT"
LOW_CONFIDENCE = "LOW_CONFIDENCE"
NOT_REGISTERED = "NOT_REGISTERED"
BLOCKED = "BLOCKED"
INACTIVE = "INACTIVE"
EXPIRED = "EXPIRED"
REGISTERED = "REGISTERED"
SYSTEM_ERROR = "SYSTEM_ERROR"


class ReadFacts(Protocol):
    """What the rule needs from a plate read (``anpr_core.types.PlateRead`` fits)."""

    @property
    def format_valid(self) -> bool: ...
    @property
    def confidence(self) -> float: ...


class VehicleFacts(Protocol):
    @property
    def id(self) -> int: ...
    @property
    def status(self) -> str: ...
    @property
    def valid_until(self) -> date | None: ...


class Registry(Protocol):
    def get_exact(self, plate: str) -> VehicleFacts | None:
        """The registered vehicle whose normalised plate equals ``plate`` exactly, or None."""
        ...


@dataclass(frozen=True)
class Decision:
    decision: DecisionValue
    reason: str
    entry_type: EntryType
    vehicle_id: int | None = None

    @property
    def outcome(self) -> str:
        """Initial entry outcome: Allow needs nothing more; Check waits for the guard."""
        return "auto_allowed" if self.decision == "allow" else "pending"


def _check(reason: str, entry_type: EntryType = "unknown", vehicle_id: int | None = None):
    return Decision("check", reason, entry_type, vehicle_id)


def decide(
    read: ReadFacts | None,
    plate: str | None,
    registry: Registry,
    confidence_threshold: float,
    today: date,
    *,
    guard_corrected: bool = False,
) -> Decision:
    """Apply the rule. ``plate`` is the normalised plate to look up.

    A guard-corrected plate skips the format and confidence checks (a person typed it),
    but still needs an exact match with an active vehicle to become Allow.
    """
    if not plate or (read is None and not guard_corrected):
        return _check(UNREADABLE)
    if not guard_corrected:
        assert read is not None
        if read.format_valid is not True:
            return _check(INVALID_FORMAT)
        # Written so that a NaN or missing confidence also fails.
        if not (read.confidence >= confidence_threshold):
            return _check(LOW_CONFIDENCE)

    vehicle = registry.get_exact(plate)
    if vehicle is None:
        return _check(NOT_REGISTERED, "visitor")
    if vehicle.status == "blocked":
        return _check(BLOCKED, "registered", vehicle.id)
    if vehicle.status != "active":
        return _check(INACTIVE, "registered", vehicle.id)
    if vehicle.valid_until is not None and vehicle.valid_until < today:
        return _check(EXPIRED, "registered", vehicle.id)
    return Decision("allow", REGISTERED, "registered", vehicle.id)


def safe_decide(
    read: ReadFacts | None,
    plate: str | None,
    registry: Registry,
    confidence_threshold: float,
    today: date,
    *,
    guard_corrected: bool = False,
) -> Decision:
    """``decide`` that never raises: any error becomes Check ``SYSTEM_ERROR``."""
    try:
        return decide(
            read, plate, registry, confidence_threshold, today, guard_corrected=guard_corrected
        )
    except Exception:
        log.exception("Decision failed; falling back to Check")
        return system_error()


def system_error() -> Decision:
    return _check(SYSTEM_ERROR)
