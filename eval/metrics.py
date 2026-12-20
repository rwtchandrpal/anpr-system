"""Evaluation metrics (PRD E-3, E-5, E-6). Pure functions so they can be unit-tested."""

from dataclasses import dataclass

Box = tuple[int, int, int, int]


def iou(a: Box, b: Box) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def match_boxes(
    predicted: list[tuple[Box, float]], truth: list[Box], threshold: float = 0.5
) -> list[tuple[float, bool]]:
    """Greedy match by score. Returns (score, is_true_positive) for every prediction."""
    used: set[int] = set()
    results = []
    for box, score in sorted(predicted, key=lambda p: p[1], reverse=True):
        best, best_iou = None, threshold
        for i, gt in enumerate(truth):
            if i in used:
                continue
            value = iou(box, gt)
            if value >= best_iou:
                best, best_iou = i, value
        if best is not None:
            used.add(best)
        results.append((score, best is not None))
    return results


@dataclass
class DetectionScore:
    precision: float
    recall: float
    ap50: float
    tp: int
    fp: int
    fn: int


def detection_score(matches: list[tuple[float, bool]], n_truth: int) -> DetectionScore:
    """Precision/recall over all predictions and AP@0.5 (all-point interpolation)."""
    ordered = sorted(matches, key=lambda m: m[0], reverse=True)
    tp = sum(1 for _, ok in ordered if ok)
    fp = len(ordered) - tp
    precisions, recalls, hits = [], [], 0
    for k, (_, ok) in enumerate(ordered, start=1):
        hits += ok
        precisions.append(hits / k)
        recalls.append(hits / n_truth if n_truth else 0.0)
    ap, prev_recall = 0.0, 0.0
    for i, r in enumerate(recalls):
        if r > prev_recall:
            ap += (r - prev_recall) * max(precisions[i:])
            prev_recall = r
    return DetectionScore(
        precision=tp / len(ordered) if ordered else 0.0,
        recall=tp / n_truth if n_truth else 0.0,
        ap50=ap,
        tp=tp,
        fp=fp,
        fn=n_truth - tp,
    )


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(predictions: list[str], truths: list[str]) -> float:
    """Character error rate: total edits / total ground-truth characters."""
    edits = sum(edit_distance(p, t) for p, t in zip(predictions, truths, strict=True))
    chars = sum(len(t) for t in truths)
    return edits / chars if chars else 0.0


def exact_match(predictions: list[str], truths: list[str]) -> float:
    pairs = list(zip(predictions, truths, strict=True))
    return sum(p == t for p, t in pairs) / len(pairs) if pairs else 0.0


@dataclass
class ThreeWay:
    """What the gate would do with each read (PRD E-5).

    accepted = the system trusts the read (valid format and confidence >= threshold), so a
    registered plate would get Allow. A wrong accepted read is the dangerous case.
    """

    accepted_correct: int
    accepted_wrong: int
    rejected: int

    @property
    def total(self) -> int:
        return self.accepted_correct + self.accepted_wrong + self.rejected

    @property
    def coverage(self) -> float:
        return (self.accepted_correct + self.accepted_wrong) / self.total if self.total else 0.0

    @property
    def accepted_accuracy(self) -> float:
        accepted = self.accepted_correct + self.accepted_wrong
        return self.accepted_correct / accepted if accepted else 1.0


def three_way(
    reads: list[tuple[str, bool, float]], truths: list[str], threshold: float
) -> ThreeWay:
    """``reads``: (plate, format_valid, confidence) per sample."""
    ok = wrong = rejected = 0
    for (plate, valid, confidence), truth in zip(reads, truths, strict=True):
        if valid and confidence >= threshold:
            if plate == truth:
                ok += 1
            else:
                wrong += 1
        else:
            rejected += 1
    return ThreeWay(ok, wrong, rejected)


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)
