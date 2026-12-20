"""Evaluation harness (ACC-04): run the real pipeline on a labelled set and report tables.

    python eval/run.py --labels data/test_locked/labels.csv --models models \
        [--threshold 0.80] [--name baseline] [--out eval/results] \
        [--image-root data/public] [--source zenodo_bapatla] [--exclude-conditions augmented] \
        [--recognizer easyocr|paddle|tesseract]

Reports (PRD E-3, E-5, E-6):
- detection precision / recall / AP@0.5 (IoU 0.5), on images whose plates all have boxes
  (an image with plate text but no box, e.g. a text-only public set, is skipped here);
- OCR exact match and CER on ground-truth crops (isolates the recogniser);
- end-to-end exact match on detector crops, raw and with grammar correction;
- three-way outcome (accepted-correct / accepted-wrong / rejected) at the threshold;
- per-stage latency (mean and p95);
- the same end-to-end numbers per slice (layout, conditions).

``--recognizer`` swaps the manifest's OCR for an off-the-shelf engine from
``ocr_baselines.py`` (zero-shot baselines, ACC-05); the detector and grammar stay the same.

Uses ``anpr_core`` directly, so the numbers come from the same code as the app (D3).
Results go to ``<out>/<name>.json`` and ``<out>/<name>.md``. The locked test set is for
final numbers only: never pick models or thresholds by looking at it.
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import cv2

from labels import ImageLabel, read_images
from metrics import (
    cer,
    detection_score,
    exact_match,
    match_boxes,
    percentile,
    three_way,
)


def select(images: list[ImageLabel], source: str, exclude: set[str]) -> list[ImageLabel]:
    """Keep images from ``source`` (if given) with none of the ``exclude`` condition tags."""
    return [
        label
        for label in images
        if (not source or label.source == source)
        and not any(exclude & set(p.conditions) for p in label.plates)
    ]


def evaluate(images: list[ImageLabel], root: Path, pipeline, threshold: float) -> dict:
    from anpr_core.grammar import correct, normalize, normalize_with_confidences
    from anpr_core.pipeline import crop_box
    from anpr_core.types import PlateBox

    all_matches, n_truth, n_det_images = [], 0, 0
    gt_crop_preds, gt_crop_truths = [], []
    e2e_raw, e2e_fixed, e2e_truths, e2e_reads = [], [], [], []
    slices: dict[str, list[tuple[str, str]]] = defaultdict(list)
    latency: dict[str, list[float]] = defaultdict(list)

    for label in images:
        image = cv2.imread(str(root / label.image))
        if image is None:
            raise FileNotFoundError(root / label.image)
        # Detection: skip images with a plate that has text but no box (box not labelled),
        # or every detection there would count as a false positive.
        if all(p.box or not p.plate for p in label.plates):
            truth_boxes = [p.box for p in label.plates if p.box]
            n_truth += len(truth_boxes)
            n_det_images += 1
            boxes = pipeline.detector.detect(image)
            all_matches += match_boxes([(b.xyxy, b.score) for b in boxes], truth_boxes)

        # OCR on ground-truth crops.
        readable = [p for p in label.plates if p.box and p.plate]
        if readable:
            crops = [crop_box(image, PlateBox(p.box, 1.0)) for p in readable]
            for p, text in zip(readable, pipeline.recognizer.recognize(crops), strict=True):
                gt_crop_preds.append(correct(normalize(text.text)).plate)
                gt_crop_truths.append(p.plate)

        # End-to-end: only images with exactly one readable plate have a single right answer.
        if len(label.plates) == 1 and label.plates[0].plate:
            truth = label.plates[0].plate
            read = pipeline.read_plate(image)
            if read is None:
                raw, fixed, reading = "", "", ("", False, 0.0)
            else:
                raw = normalize_with_confidences(read.raw_text, read.char_confidences)[0]
                fixed = read.plate
                reading = (read.plate, read.format_valid, read.confidence)
                for stage, ms in read.latency_ms.items():
                    latency[stage].append(ms)
            e2e_raw.append(raw)
            e2e_fixed.append(fixed)
            e2e_truths.append(truth)
            e2e_reads.append(reading)
            plate = label.plates[0]
            for tag in [f"layout={plate.layout}", *(f"cond={c}" for c in plate.conditions)]:
                slices[tag].append((fixed, truth))

    det = detection_score(all_matches, n_truth)
    outcome = three_way(e2e_reads, e2e_truths, threshold)
    return {
        "images": len(images),
        "detection": {
            "images": n_det_images,
            "precision": det.precision,
            "recall": det.recall,
            "ap50": det.ap50,
            "tp": det.tp,
            "fp": det.fp,
            "fn": det.fn,
        },
        "ocr_on_gt_crops": {
            "n": len(gt_crop_truths),
            "exact_match": exact_match(gt_crop_preds, gt_crop_truths),
            "cer": cer(gt_crop_preds, gt_crop_truths),
        },
        "end_to_end": {
            "n": len(e2e_truths),
            "exact_match_raw": exact_match(e2e_raw, e2e_truths),
            "exact_match_grammar": exact_match(e2e_fixed, e2e_truths),
            "cer_grammar": cer(e2e_fixed, e2e_truths),
        },
        "three_way": {
            "threshold": threshold,
            "accepted_correct": outcome.accepted_correct,
            "accepted_wrong": outcome.accepted_wrong,
            "rejected": outcome.rejected,
            "coverage": outcome.coverage,
            "accepted_accuracy": outcome.accepted_accuracy,
        },
        "latency_ms": {
            stage: {"mean": sum(v) / len(v), "p95": percentile(v, 0.95)}
            for stage, v in latency.items()
        },
        "slices": {
            tag: {
                "n": len(pairs),
                "exact_match": exact_match([a for a, _ in pairs], [b for _, b in pairs]),
            }
            for tag, pairs in sorted(slices.items())
        },
    }


def to_markdown(name: str, result: dict) -> str:
    d, o, e, t = (
        result["detection"],
        result["ocr_on_gt_crops"],
        result["end_to_end"],
        result["three_way"],
    )
    lines = [
        f"# Evaluation: {name}",
        "",
        f"Models: `{result['model_version']}` · labels: `{result['labels']}` · "
        f"filters: `{result.get('filters', {})}` · images: {result['images']} · "
        f"run: {result['run_at']}",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Detection precision / recall (images={d['images']}) | "
        f"{d['precision']:.3f} / {d['recall']:.3f} |",
        f"| Detection AP@0.5 | {d['ap50']:.3f} |",
        f"| OCR exact match on true crops (n={o['n']}) | {o['exact_match']:.3f} |",
        f"| OCR CER on true crops | {o['cer']:.3f} |",
        f"| End-to-end exact match, raw (n={e['n']}) | {e['exact_match_raw']:.3f} |",
        f"| End-to-end exact match, with grammar | {e['exact_match_grammar']:.3f} |",
        f"| Accepted correct / **wrong** / rejected (τ={t['threshold']}) | "
        f"{t['accepted_correct']} / **{t['accepted_wrong']}** / {t['rejected']} |",
        f"| Coverage / accuracy when accepted | {t['coverage']:.3f} / "
        f"{t['accepted_accuracy']:.3f} |",
    ]
    for stage, v in result["latency_ms"].items():
        lines.append(f"| Latency {stage} mean / p95 (ms) | {v['mean']:.1f} / {v['p95']:.1f} |")
    if result["slices"]:
        lines += ["", "| Slice | n | Exact match |", "|---|---|---|"]
        lines += [
            f"| {k} | {v['n']} | {v['exact_match']:.3f} |" for k, v in result["slices"].items()
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate the recognition pipeline")
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--models", type=Path, default=Path("models"))
    parser.add_argument("--threshold", type=float, default=0.80)
    parser.add_argument("--name", default="run")
    parser.add_argument("--out", type=Path, default=Path("eval/results"))
    parser.add_argument(
        "--image-root", type=Path, help="folder image paths are relative to (default: labels')"
    )
    parser.add_argument("--source", default="", help="only images from this source")
    parser.add_argument(
        "--exclude-conditions", default="", help="skip images with any of these ;-separated tags"
    )
    parser.add_argument(
        "--recognizer",
        default="",
        choices=["", "easyocr", "paddle", "tesseract"],
        help="use an off-the-shelf OCR engine instead of the manifest's (baselines)",
    )
    parser.add_argument("--limit", type=int, default=0, help="only the first N images (smoke runs)")
    args = parser.parse_args(argv)

    from anpr_core.models import load_pipeline

    pipeline = load_pipeline(args.models)
    if args.recognizer:
        from dataclasses import replace

        from ocr_baselines import RECOGNIZERS

        pipeline = replace(pipeline, recognizer=RECOGNIZERS[args.recognizer]())
    images = select(
        read_images(args.labels), args.source, set(filter(None, args.exclude_conditions.split(";")))
    )
    if args.limit:
        images = images[: args.limit]
    result = evaluate(images, args.image_root or args.labels.parent, pipeline, args.threshold)
    result |= {
        "model_version": pipeline.model_version,
        "labels": str(args.labels),
        "filters": {
            "source": args.source,
            "exclude_conditions": args.exclude_conditions,
            "limit": args.limit,
        },
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{args.name}.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    markdown = to_markdown(args.name, result)
    (args.out / f"{args.name}.md").write_text(markdown, encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles can't print τ in cp1252
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
