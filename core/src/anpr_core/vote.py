"""Character-position voting across several reads of one vehicle (PRD R-8, architecture §5.2).

Reads are normalised first. The most common length wins (ties: higher summed confidence);
reads of other lengths are outvoted. At each position the character with the highest summed
confidence wins. A character's voted confidence is its summed confidence divided by the
number of reads that took part, so any disagreement lowers it: three reads that agree at 0.9
give 0.9, two of three agreeing give at most 0.6. The plate confidence is the weakest
character, as for a single read.
"""

from collections import defaultdict
from dataclasses import dataclass

from anpr_core.grammar import normalize_with_confidences
from anpr_core.types import TextRead


@dataclass(frozen=True)
class Vote:
    text: str
    confidence: float
    char_confidences: list[float]
    reads_used: int
    """Reads of the winning length (the ones that voted)."""
    reads_total: int
    """Non-empty reads given."""


def _normalised(read: TextRead) -> tuple[str, list[float]]:
    text, confs = normalize_with_confidences(read.text, read.char_confidences)
    if confs is None:  # no per-character confidences: use the read's confidence everywhere
        confs = [float(read.confidence)] * len(text)
    return text, [float(c) for c in confs]


def vote(reads: list[TextRead]) -> Vote | None:
    """Combine reads of the same plate. Returns None if every read is empty."""
    items = [_normalised(r) for r in reads]
    items = [(t, c) for t, c in items if t]
    if not items:
        return None

    by_length: dict[int, list[tuple[str, list[float]]]] = defaultdict(list)
    for text, confs in items:
        by_length[len(text)].append((text, confs))
    length = max(by_length, key=lambda n: (len(by_length[n]), sum(sum(c) for _, c in by_length[n])))
    group = by_length[length]

    chars, confidences = [], []
    for i in range(length):
        scores: dict[str, float] = defaultdict(float)
        for text, confs in group:
            scores[text[i]] += confs[i]
        # Highest summed confidence; ties go to the alphabetically first for repeatability.
        char = min(scores, key=lambda c: (-scores[c], c))
        chars.append(char)
        confidences.append(min(1.0, scores[char] / len(group)))

    return Vote(
        text="".join(chars),
        confidence=min(confidences),
        char_confidences=confidences,
        reads_used=len(group),
        reads_total=len(items),
    )
