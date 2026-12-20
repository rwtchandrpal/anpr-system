"""One test per decision branch (architecture §6). No database needed."""

import math
from dataclasses import dataclass
from datetime import date

import pytest

from gate_api.services import decision as d

TODAY = date(2026, 12, 20)
THRESHOLD = 0.80


@dataclass
class Read:
    format_valid: bool = True
    confidence: float = 0.95


@dataclass
class Vehicle:
    id: int = 7
    status: str = "active"
    valid_until: date | None = None


class Registry:
    def __init__(self, vehicles: dict[str, Vehicle] | None = None) -> None:
        self.vehicles = vehicles or {}
        self.lookups: list[str] = []

    def get_exact(self, plate: str) -> Vehicle | None:
        self.lookups.append(plate)
        return self.vehicles.get(plate)


class BrokenRegistry:
    def get_exact(self, plate: str):
        raise RuntimeError("database down")


PLATE = "MH12AB1234"


def run(read=None, plate=PLATE, registry=None, **kw) -> d.Decision:
    registry = registry if registry is not None else Registry({PLATE: Vehicle()})
    return d.decide(read, plate, registry, THRESHOLD, TODAY, **kw)


def test_registered_active_vehicle_is_allowed():
    result = run(Read())
    assert result == d.Decision("allow", d.REGISTERED, "registered", 7)
    assert result.outcome == "auto_allowed"


@pytest.mark.parametrize("plate", [None, ""])
def test_no_plate_is_unreadable(plate):
    result = run(Read(), plate=plate)
    assert (result.decision, result.reason, result.entry_type) == ("check", d.UNREADABLE, "unknown")
    assert result.outcome == "pending"


def test_no_read_is_unreadable():
    assert run(None).reason == d.UNREADABLE


def test_invalid_format_is_checked_even_if_registered():
    result = run(Read(format_valid=False))
    assert (result.decision, result.reason) == ("check", d.INVALID_FORMAT)


@pytest.mark.parametrize("confidence", [0.79, 0.0, math.nan])
def test_low_confidence_is_checked_even_if_registered(confidence):
    result = run(Read(confidence=confidence))
    assert (result.decision, result.reason) == ("check", d.LOW_CONFIDENCE)


def test_confidence_equal_to_threshold_passes():
    assert run(Read(confidence=THRESHOLD)).decision == "allow"


def test_not_registered_is_visitor():
    result = run(Read(), registry=Registry())
    assert (result.decision, result.reason, result.entry_type) == (
        "check",
        d.NOT_REGISTERED,
        "visitor",
    )
    assert result.vehicle_id is None


def test_lookup_is_exact_plate_only():
    registry = Registry({PLATE: Vehicle()})
    assert run(Read(), plate="MH12AB1235", registry=registry).reason == d.NOT_REGISTERED
    assert registry.lookups == ["MH12AB1235"]


@pytest.mark.parametrize(
    ("status", "reason"),
    [("blocked", d.BLOCKED), ("inactive", d.INACTIVE), ("unknown-status", d.INACTIVE)],
)
def test_non_active_vehicle_is_checked(status, reason):
    result = run(Read(), registry=Registry({PLATE: Vehicle(status=status)}))
    assert (result.decision, result.reason, result.entry_type, result.vehicle_id) == (
        "check",
        reason,
        "registered",
        7,
    )


def test_expired_vehicle_is_checked():
    registry = Registry({PLATE: Vehicle(valid_until=date(2026, 12, 19))})
    result = run(Read(), registry=registry)
    assert (result.decision, result.reason) == ("check", d.EXPIRED)


def test_valid_until_today_is_still_allowed():
    registry = Registry({PLATE: Vehicle(valid_until=TODAY)})
    assert run(Read(), registry=registry).decision == "allow"


def test_blocked_wins_over_expired():
    registry = Registry({PLATE: Vehicle(status="blocked", valid_until=date(2020, 1, 1))})
    assert run(Read(), registry=registry).reason == d.BLOCKED


class TestGuardCorrected:
    def test_skips_format_and_confidence_checks(self):
        result = run(Read(format_valid=False, confidence=0.1), guard_corrected=True)
        assert result.decision == "allow"

    def test_works_without_a_read(self):
        assert run(None, guard_corrected=True).decision == "allow"

    def test_still_needs_exact_registry_match(self):
        result = run(Read(), plate="MH12AB9999", guard_corrected=True)
        assert (result.decision, result.reason) == ("check", d.NOT_REGISTERED)

    def test_still_checks_vehicle_status(self):
        registry = Registry({PLATE: Vehicle(status="blocked")})
        assert run(None, registry=registry, guard_corrected=True).reason == d.BLOCKED

    def test_empty_plate_is_unreadable(self):
        assert run(None, plate="", guard_corrected=True).reason == d.UNREADABLE


def test_safe_decide_turns_errors_into_system_error():
    result = d.safe_decide(Read(), PLATE, BrokenRegistry(), THRESHOLD, TODAY)
    assert (result.decision, result.reason, result.entry_type) == (
        "check",
        d.SYSTEM_ERROR,
        "unknown",
    )


def test_safe_decide_passes_through_normal_result():
    result = d.safe_decide(Read(), PLATE, Registry({PLATE: Vehicle()}), THRESHOLD, TODAY)
    assert result.decision == "allow"
