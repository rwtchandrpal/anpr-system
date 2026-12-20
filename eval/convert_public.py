"""Convert downloaded public plate datasets to our ``labels.csv`` format (ACC-02).

    python eval/convert_public.py --public-dir data/public --out data/public/labels.csv

Reads the datasets listed in ``data/README.md`` ("In use") from their folders under
``--public-dir`` and writes one combined labels file. Image paths are relative to the output
file's folder. A dataset whose folder is missing is skipped with a message.

What each dataset gives (see ``data/README.md`` for the full warnings):

- ``zenodo_bapatla``: plate text, no boxes. The ``C (N).png`` group is left out (mostly
  non-Indian plates). Text that is not a valid Indian plate is kept but tagged
  ``text_unverified``, so it can be checked by hand or filtered out.
- ``npds``: plate boxes, no text. Every image is greyscale and stretched to 640x640; train
  images are augmented copies (flips, 90-degree turns, noise). All copies of one photo share
  a ``group``, so ``split.py`` keeps them in the same split.

The raw files are never changed. ``layout`` and ``capture_day`` are left empty (unknown).
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from anpr_core.grammar import is_valid, normalize
from labels import write_rows

ZENODO_DIR = "zenodo_bapatla_13954136/raw"
NPDS_DIR = "mendeley_npds_sxrnr7hwtk/raw"

# The sheet says "C1.png" / "Y1.png"; the files are "C (1).png" / "y (1).jpg".
_NUMBERED = re.compile(r"^([CY])(\d+)$", re.IGNORECASE)
# Roboflow export names: "<original>_jpg.rf.<hash>.jpg"
_ROBOFLOW_COPY = re.compile(r"\.rf\.[0-9a-f]+\.jpg$")


def _row(image: str, source: str, **fields: str) -> dict[str, str]:
    row = dict.fromkeys(("plate", "x1", "y1", "x2", "y2", "layout", "conditions"), "")
    row.update(image=image, source=source, capture_day="", group="")
    row.update(fields)
    return row


def _sheet_key(name: str) -> str:
    stem = Path(name).stem
    m = _NUMBERED.match(stem)
    return (f"{m[1]} ({m[2]})" if m else stem).lower()


def zenodo_rows(root: Path, rel: str, stats: Counter) -> list[dict[str, str]]:
    """Rows for the Bapatla (Zenodo 13954136) set: one plate text per image, no box."""
    import openpyxl  # lazy: only this dataset needs it

    files = {Path(f.name).stem.lower(): f.name for f in (root / "images").iterdir()}
    sheet = openpyxl.load_workbook(root / "number_plate.xlsx", read_only=True).active
    rows = []
    for values in list(sheet.iter_rows(values_only=True))[1:]:
        name, text = (values + (None, None))[:2]
        if not name:
            continue
        key = _sheet_key(str(name))
        if key.startswith("c ("):
            stats["zenodo: skipped C group (non-Indian)"] += 1
            continue
        if key not in files:
            stats["zenodo: skipped, no matching image"] += 1
            continue
        plate = normalize(str(text or ""))
        if not plate:
            stats["zenodo: skipped, empty text"] += 1
            continue
        conditions = "" if is_valid(plate) else "text_unverified"
        stats[f"zenodo: {'unverified' if conditions else 'valid'} text"] += 1
        rows.append(
            _row(f"{rel}/images/{files[key]}", "zenodo_bapatla", plate=plate, conditions=conditions)
        )
    return rows


def npds_rows(root: Path, rel: str, stats: Counter) -> list[dict[str, str]]:
    """Rows for the NPDS (Mendeley sxrnr7hwtk) set: plate boxes from COCO, no text."""
    rows = []
    for part in ("train", "valid", "test"):
        coco_path = root / part / "_annotations.coco.json"
        if not coco_path.exists():
            continue
        coco = json.loads(coco_path.read_text(encoding="utf-8"))
        boxes: dict[int, list[list[float]]] = {}
        for ann in coco["annotations"]:
            boxes.setdefault(ann["image_id"], []).append(ann["bbox"])
        tags = "greyscale;stretched" + (";augmented" if part == "train" else "")
        for image in coco["images"]:
            name = image["file_name"]
            path = f"{rel}/{part}/{name}"
            group = "npds:" + _ROBOFLOW_COPY.sub("", name).lower()
            common = {"conditions": tags, "group": group}
            kept = 0
            for x, y, w, h in boxes.get(image["id"], []):
                x1, y1 = max(0, round(x)), max(0, round(y))
                x2, y2 = min(image["width"], round(x + w)), min(image["height"], round(y + h))
                if x2 <= x1 or y2 <= y1:
                    stats["npds: skipped empty box"] += 1
                    continue
                rows.append(_row(path, "npds", x1=str(x1), y1=str(y1), x2=str(x2), y2=str(y2),
                                 **common))
                kept += 1
            if not kept:
                rows.append(_row(path, "npds", **common))
                stats["npds: image without plate"] += 1
            stats[f"npds: {part} images"] += 1
    return rows


def convert(public_dir: Path, out: Path) -> tuple[list[dict[str, str]], Counter]:
    stats: Counter = Counter()
    rows: list[dict[str, str]] = []
    for folder, reader in ((ZENODO_DIR, zenodo_rows), (NPDS_DIR, npds_rows)):
        root = public_dir / folder
        if not root.is_dir():
            print(f"skipping {folder}: not found", file=sys.stderr)
            continue
        rel = root.resolve().relative_to(out.parent.resolve()).as_posix()
        rows.extend(reader(root, rel, stats))
    return rows, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert public plate datasets to labels.csv")
    parser.add_argument("--public-dir", type=Path, default=Path("data/public"))
    parser.add_argument("--out", type=Path, default=Path("data/public/labels.csv"))
    args = parser.parse_args(argv)
    rows, stats = convert(args.public_dir, args.out)
    write_rows(args.out, rows)
    for key, value in sorted(stats.items()):
        print(f"{key}: {value}")
    print(f"wrote {len(rows)} rows, {len({r['image'] for r in rows})} images to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
