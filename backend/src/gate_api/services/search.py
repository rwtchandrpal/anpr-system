"""Plate search and near-match suggestions (PRD A-4, architecture §6 and §7.4).

Queries are normalised like OCR output. ``search_entries`` tries, in order:
exact (``plate = q``), partial (``plate LIKE %q%``, 3+ characters), then fuzzy (trigram
``plate % q``, re-ranked by an OCR-aware edit distance where look-alike swaps cost less).

``suggest_vehicle`` finds a registered vehicle one OCR-aware edit away from a Check plate,
for "Did you mean …?". It never changes a decision (D5).
"""

from dataclasses import dataclass
from functools import cache

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from anpr_core.grammar import normalize
from anpr_core.grammar.correct import TO_DIGIT, TO_LETTER
from gate_api.models import Entry, RegisteredVehicle

LOOKALIKE_COST = 0.5
MIN_PARTIAL = 3
FUZZY_LIMIT = 50
SUGGEST_MAX_DISTANCE = 1.0


@cache
def _lookalikes() -> frozenset[frozenset[str]]:
    pairs = {frozenset((a, b)) for a, b in TO_DIGIT.items()}
    pairs |= {frozenset((a, b)) for a, b in TO_LETTER.items()}
    return frozenset(pairs)


def ocr_distance(a: str, b: str) -> float:
    """Edit distance where swapping look-alike characters (O/0, B/8, …) costs 0.5."""
    pairs = _lookalikes()
    prev = [float(j) for j in range(len(b) + 1)]
    for i, ca in enumerate(a, start=1):
        cur = [float(i)]
        for j, cb in enumerate(b, start=1):
            if ca == cb:
                sub = 0.0
            elif frozenset((ca, cb)) in pairs:
                sub = LOOKALIKE_COST
            else:
                sub = 1.0
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + sub))
        prev = cur
    return prev[-1]


@dataclass
class EntrySearch:
    entries: list[Entry]
    total: int
    match: str
    """``all`` (no query), ``exact``, ``partial``, ``fuzzy`` or ``none``."""


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_entries(
    db: Session, base: Select, q: str | None, *, limit: int, offset: int
) -> EntrySearch:
    """``base`` is ``select(Entry)`` with the caller's filters (dates, decision, …)."""

    def page(query: Select, match: str) -> EntrySearch:
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = db.scalars(
            query.order_by(Entry.captured_at.desc(), Entry.id.desc()).limit(limit).offset(offset)
        ).all()
        return EntrySearch(list(rows), total, match)

    plate = normalize(q or "")
    if not plate:
        return page(base, "all")
    exact = page(base.where(Entry.plate == plate), "exact")
    if exact.total or len(plate) < MIN_PARTIAL:
        return exact
    partial = page(base.where(Entry.plate.like(f"%{_escape(plate)}%", escape="\\")), "partial")
    if partial.total:
        return partial

    # Fuzzy: trigram candidates, best OCR-aware distance first, then newest.
    candidates = db.scalars(
        base.where(Entry.plate.op("%")(plate))
        .order_by(func.similarity(Entry.plate, plate).desc())
        .limit(FUZZY_LIMIT * 4)
    ).all()
    ranked = sorted(
        candidates,
        key=lambda e: (ocr_distance(plate, e.plate or ""), -e.captured_at.timestamp(), -e.id),
    )[:FUZZY_LIMIT]
    return EntrySearch(ranked[offset : offset + limit], len(ranked), "fuzzy" if ranked else "none")


def suggest_vehicle(db: Session, plate: str | None) -> RegisteredVehicle | None:
    """The one registered vehicle within OCR-aware distance 1 of ``plate``, if exactly one
    is closest. Exact matches are not suggestions (the decision handles them)."""
    plate = normalize(plate or "")
    if len(plate) < 4:
        return None
    candidates = db.scalars(
        select(RegisteredVehicle)
        .where(RegisteredVehicle.plate.op("%")(plate), RegisteredVehicle.plate != plate)
        .order_by(func.similarity(RegisteredVehicle.plate, plate).desc())
        .limit(20)
    ).all()
    scored = sorted((ocr_distance(plate, v.plate), v.id, v) for v in candidates)
    scored = [s for s in scored if s[0] <= SUGGEST_MAX_DISTANCE]
    if not scored or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None  # nothing close, or two equally close: don't guess
    return scored[0][2]
